"""Thin wrapper around Google's Gemini API (free tier available via Google AI Studio).

Set GEMINI_API_KEY (get one free at https://aistudio.google.com/apikey).
Optionally set GEMINI_MODEL to force a model; otherwise the newest available
"Flash" model is picked automatically, since Flash models are the ones Google
has offered on the free tier.
"""
from __future__ import annotations

import json
import os
import time
import re
from functools import lru_cache
from pathlib import Path


REQUEST_TIMEOUT_S = 75   # one request may not take longer than this


class LLMUnavailable(RuntimeError):
    """No key, no network, quota used up, or the model rejected the request."""


# Fallback list if the model listing call fails. Edit if Google renames models.
KNOWN_FLASH = ["gemini-flash-latest", "gemini-2.5-flash", "gemini-flash-lite-latest"]


ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def _load_env_file() -> None:
    """Read GEMINI_API_KEY from a .env file next to app.py, if not already set."""
    if os.environ.get("GEMINI_API_KEY") or not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
        name, sep, value = line.partition("=")
        if sep and name.strip() == "GEMINI_API_KEY" and value.strip():
            os.environ["GEMINI_API_KEY"] = value.strip().strip('"').strip("'")


_load_env_file()


def has_key() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))


_key_in_use: str | None = None


def reload_key() -> None:
    """If the key in the environment changed (e.g. arrived from Streamlit secrets), start afresh."""
    global _key_in_use
    current = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if current != _key_in_use:
        _key_in_use = current
        _client.cache_clear()
        available_models.cache_clear()


def set_api_key(key: str, remember: bool = False) -> None:
    """Use this key from now on; optionally save it to .env (never commit/share that file)."""
    key = key.strip().strip('"').strip("'")
    os.environ["GEMINI_API_KEY"] = key
    os.environ.pop("GOOGLE_API_KEY", None)  # the SDK prefers GOOGLE_API_KEY if both exist
    _client.cache_clear()
    available_models.cache_clear()
    if remember:
        ENV_FILE.write_text(f"GEMINI_API_KEY={key}\n", encoding="utf-8")


def forget_api_key() -> None:
    os.environ.pop("GEMINI_API_KEY", None)
    _client.cache_clear()
    available_models.cache_clear()
    if ENV_FILE.exists():
        ENV_FILE.unlink()


@lru_cache(maxsize=1)
def _client():
    try:
        from google import genai
    except ImportError as exc:  # pragma: no cover
        raise LLMUnavailable("google-genai package not installed (pip install -r requirements.txt)") from exc
    if not has_key():
        raise LLMUnavailable("No Gemini API key is set (see README).")
    from google.genai import types
    # The SDK otherwise retries silently up to 5x with long back-off and no time limit,
    # which stacked with our own retries made one read take 10+ minutes. We retry ourselves.
    return genai.Client(http_options=types.HttpOptions(
        timeout=REQUEST_TIMEOUT_S * 1000,
        retry_options=types.HttpRetryOptions(attempts=1)))


def _version_key(name: str) -> tuple:
    nums = [int(n) for n in re.findall(r"\d+", name.split("/")[-1])[:3]]
    return tuple(nums) + (0,) * (3 - len(nums))


@lru_cache(maxsize=1)
def available_models() -> list[str]:
    """Text+vision 'flash' models this key can call, newest first."""
    try:
        names = []
        for m in _client().models.list():
            name = m.name.split("/")[-1]
            actions = m.supported_actions or []
            if "generateContent" not in actions or "flash" not in name:
                continue
            if any(bad in name for bad in ("image", "tts", "audio", "live", "embedding", "exp")):
                continue
            names.append(name)
        names.sort(key=lambda n: ("preview" not in n, "lite" not in n, _version_key(n)), reverse=True)
        return names or KNOWN_FLASH
    except LLMUnavailable:
        raise
    except Exception as exc:
        code = getattr(exc, "code", None)
        if code in (400, 401, 403) and "key" in str(exc).lower():
            raise LLMUnavailable("Gemini rejected the API key. Click 'Change / remove key' "
                                 "and paste a key from aistudio.google.com/apikey.") from exc
        return KNOWN_FLASH


def default_model() -> str:
    return os.environ.get("GEMINI_MODEL") or available_models()[0]


last_model_used: str | None = None  # shown in the app after a call

RETRY_WAITS = [3]         # one retry on the chosen model after 3 s
MAX_OTHER_MODELS = 3      # then try up to this many other models, once each (at least one "lite")
TOTAL_BUDGET_S = 150      # never keep the user waiting longer than this
last_attempts: list[dict] = []  # [{model, seconds, result}] of the latest call, for the UI


def _call_once(model: str, contents, config: dict):
    """One request. Returns the response, or raises LLMUnavailable with retryable flag."""
    from google.genai import errors

    level = config.get("thinking_config")
    if isinstance(level, str):  # "minimal" / "low": resolved for this model
        config = {**config, "thinking_config": _thinking(model, level)}
    try:
        return _client().models.generate_content(model=model, contents=contents, config=config)
    except errors.ClientError as exc:
        msg = str(exc.message or exc)
        if exc.code == 400 and "think" in msg.lower() and "thinking_config" in config:
            if level == "minimal":  # not supported by this model: next fastest setting
                return _call_once(model, contents, {**config, "thinking_config": "low"})
            # this model doesn't accept our speed setting: run it with its default thinking
            return _call_once(model, contents, {k: v for k, v in config.items() if k != "thinking_config"})
        if exc.code in (401, 403) or "api key" in msg.lower():
            raise LLMUnavailable("Gemini rejected the API key.") from exc
        if exc.code == 429:
            err = LLMUnavailable(f"Free-tier limit reached for {model}.")
            err.retryable = True
            raise err from exc
        if exc.code == 404:
            err = LLMUnavailable(f"Model '{model}' is not available to this key.")
            err.retryable = True  # try a different model
            raise err from exc
        raise LLMUnavailable(f"Gemini error {exc.code}: {msg}") from exc
    except errors.ServerError as exc:
        if exc.code == 504:
            err = LLMUnavailable(f"{model} timed out (error 504).")
            err.retryable = True
            raise err from exc
        err = LLMUnavailable(f"{model} is overloaded (error {exc.code}: {exc.message}).")
        err.retryable = True
        raise err from exc
    except LLMUnavailable:
        raise
    except Exception as exc:  # network problems etc.
        if "timeout" in type(exc).__name__.lower() or "timed out" in str(exc).lower():
            err = LLMUnavailable(f"{model} timed out.")
            err.retryable = True
            raise err from exc
        err = LLMUnavailable(f"Could not reach Gemini: {exc}")
        err.retryable = True
        raise err from exc


def fallback_models(first: str, models: list[str] | None = None, n: int | None = None) -> list[str]:
    """Models to try after `first`, best first, always including a "lite" one if there is one.

    The newest full Flash models tend to be busy at the same moments, while Flash-Lite runs
    separately, so the second backup is a lite model rather than another full one.
    """
    models = available_models() if models is None else models
    n = MAX_OTHER_MODELS if n is None else n
    full = [m for m in models if m != first and "lite" not in m]
    lite = [m for m in models if m != first and "lite" in m]
    order: list[str] = []
    for group in zip(full, lite):          # full, lite, full, lite, ...
        order += group
    order += full[len(lite):] + lite[len(full):]
    if "lite" in first:                    # already on lite: try full models first
        order = full + lite
    return order[:n]


def _why(result: str) -> str:
    """A failed attempt in plain words."""
    r = result.lower()
    if "timed out" in r:
        return "too slow"
    if "overloaded" in r or "503" in r or "500" in r:
        return "busy"
    if "limit" in r or "429" in r:
        return "free limit reached"
    if "not available" in r or "404" in r:
        return "not available to this key"
    return "error"


def _call(model: str | None, contents, config: dict):
    """Retry the chosen model once, then fall back to other Flash models, within a time budget."""
    global last_model_used
    first = model or default_model()
    others = fallback_models(first)
    last_attempts.clear()
    t_start = time.time()
    for i, m in enumerate([first, *others]):
        waits = RETRY_WAITS if i == 0 else []
        for attempt in range(len(waits) + 1):
            if time.time() - t_start > TOTAL_BUDGET_S:
                break
            t0 = time.time()
            try:
                resp = _call_once(m, contents, config)
                last_attempts.append({"model": m, "seconds": round(time.time() - t0, 1), "result": "ok"})
                last_model_used = m
                return resp
            except LLMUnavailable as exc:
                last_attempts.append({"model": m, "seconds": round(time.time() - t0, 1), "result": str(exc)[:120]})
                if not getattr(exc, "retryable", False):
                    raise
                if any(k in str(exc) for k in ("not available", "limit reached", "timed out")):
                    break  # a slow/blocked model won't do better right away: try the next one
                if attempt < len(waits):
                    time.sleep(waits[attempt])
    tried = ", ".join(f"{a['model']} ({_why(a['result'])})" for a in last_attempts)
    raise LLMUnavailable(
        "Google's free Gemini models are busy right now. Wait a minute and try again, or pick "
        f"another model in 🤖 AI settings. Tried: {tried}.")


MODES = ("quick", "normal", "careful")  # reading speed vs. care; logged in the accuracy test
_MODE_THINKING = {"quick": "minimal", "normal": "low", "careful": None}


def generate_json(prompt: str, schema: dict, image: tuple[bytes, str] | None = None,
                  system: str | None = None, model: str | None = None,
                  careful: bool = False, mode: str | None = None) -> dict:
    """Ask for JSON that follows `schema`; optional (media_bytes, mime_type): image or audio.

    mode: "quick" (least thinking, fastest), "normal" (a little thinking) or
    "careful" (the model thinks as long as it likes: slowest, for messy pages).
    """
    from google.genai import types

    mode = mode or ("careful" if careful else "normal")
    contents = []
    if image:
        contents.append(types.Part.from_bytes(data=image[0], mime_type=image[1]))
    contents.append(prompt)
    config = {"system_instruction": system, "temperature": 0,
              "response_mime_type": "application/json", "response_json_schema": schema}
    if _MODE_THINKING.get(mode):
        config["thinking_config"] = _MODE_THINKING[mode]  # resolved per model in _call_once
    try:
        resp = _call(model, contents, config)
    except LLMUnavailable as exc:
        if "error 400" not in str(exc):
            raise
        # Older models reject some schema features: fall back to plain JSON mode.
        config.pop("response_json_schema")
        contents[-1] = prompt + "\n\nReturn JSON matching this schema:\n" + json.dumps(schema)
        resp = _call(model, contents, config)
    text = resp.text or ""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.S)
        if match:
            return json.loads(match.group(0))
        raise LLMUnavailable("The model did not return readable JSON. Try again.")


def _thinking(model: str, level: str) -> dict:
    # Gemini 2.x models take a token budget (Flash allows 0 = off); newer ones take a level.
    if model.startswith("gemini-2"):
        return {"thinking_budget": 0 if level == "minimal" and "pro" not in model else 512}
    return {"thinking_level": level}


def generate_text(prompt: str, model: str | None = None) -> str:
    resp = _call(model, [prompt], {"temperature": 0.7, "thinking_config": "minimal"})
    if not resp.text:
        raise LLMUnavailable("Empty response")
    return resp.text.strip()
