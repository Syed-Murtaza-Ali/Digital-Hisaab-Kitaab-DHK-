"""Measure reading accuracy against hand-typed ground truth (Stage 6 evidence).

The easiest way to test is in the app (🧪 Accuracy tab). Use this script when you
want to re-run the *same* labelled pages with several models or modes in one go.

Usage:
  python -m tests.evaluate_extraction sample_data                 # demo pages
  python -m tests.evaluate_extraction sample_data/real            # your pages
  python -m tests.evaluate_extraction sample_data/real --model gemini-2.5-flash-lite --careful

Ground truth: every photo <name>.jpg needs <name>.json = {"entries": [...]} in the
format of sample_data/page1.json. For a PDF, page N needs <name>.pN.json.
Pages without a truth file are skipped. Each run appends to eval_runs.csv, so
you can compare settings afterwards.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

from khata import llm, metrics, pages
from khata.extract import extract_page

IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".webp"}


def labelled_pages(folder: Path):
    """Yield (label, image_bytes, truth_entries) for every page with a truth file."""
    for f in sorted(folder.iterdir()):
        suffix = f.suffix.lower()
        if suffix in IMAGE_TYPES and f.with_suffix(".json").exists():
            yield f.name, f.read_bytes(), json.loads(f.with_suffix(".json").read_text("utf-8"))["entries"]
        elif suffix == ".pdf":
            data = f.read_bytes()
            for i in range(pages.pdf_page_count(data)):
                truth = f.with_name(f"{f.stem}.p{i + 1}.json")
                if truth.exists():
                    yield f"{f.name} p{i + 1}", pages.pdf_page_image(data, i), \
                        json.loads(truth.read_text("utf-8"))["entries"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?", default="sample_data")
    ap.add_argument("--model", help="Gemini model id (default: the app's automatic choice)")
    ap.add_argument("--careful", action="store_true", help="let the model think longer")
    args = ap.parse_args()
    folder = Path(args.folder)
    mode = "careful" if args.careful else "fast"

    rows = []
    for label, image, truth in labelled_pages(folder):
        t0 = time.time()
        try:
            pred = extract_page(image, model=args.model, careful=args.careful)["entries"]
            error = ""
        except llm.LLMUnavailable as exc:
            pred, error = [], str(exc)[:200]
        secs = round(time.time() - t0, 1)
        row = {"page": label, "model": llm.last_model_used or args.model, "mode": mode,
               "seconds": secs, **metrics.compare(pred, truth), "error": error}
        rows.append(row)
        print(f"{label:<30} {secs:>6.1f} s  found {row['lines_found']}/{row['truth_lines']}"
              f"  amounts ok {row['amount_ok']}  {error}")

    if not rows:
        print(f"No labelled pages found in {folder}. See the docstring at the top of this file.")
        return
    df = pd.DataFrame(rows)
    df.to_csv(folder / "eval_results.csv", index=False)
    r = metrics.rates(df.sum(numeric_only=True))
    summary = {"run_at": datetime.now().isoformat(timespec="seconds"), "model": df.model.mode()[0],
               "mode": mode, "pages": len(df), "true_lines": int(df.truth_lines.sum()),
               "avg_seconds": round(df.seconds.mean(), 1), "errors": int((df.error != "").sum()),
               **{k: round(v, 3) if v is not None else None for k, v in r.items()}}
    runs = folder / "eval_runs.csv"
    pd.DataFrame([summary]).to_csv(runs, mode="a", header=not runs.exists(), index=False)

    print(f"\nPages: {len(df)}   True lines: {summary['true_lines']}   Avg seconds/page: {summary['avg_seconds']}")
    for k, v in r.items():
        print(f"{k.replace('_', ' ').capitalize():<18} {'—' if v is None else f'{v:.1%}'}")
    print(f"\nPer page: {folder / 'eval_results.csv'}   All runs: {runs}")


if __name__ == "__main__":
    main()
