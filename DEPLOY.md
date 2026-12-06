# Putting Digital Hisaab Kitaab online (Streamlit Community Cloud + Neon)

About 20 minutes, everything on free plans. You end up with a link like
`https://khatalens.streamlit.app` that your team and the evaluation panel can open.

| Piece | Service | Why |
|---|---|---|
| App | Streamlit Community Cloud | Runs Streamlit apps for free, straight from GitHub |
| Database | Neon (Postgres) | Free online database; data survives app restarts and is shared by the team |
| AI | Gemini API | Free tier, as on your laptop |

On your laptop nothing changes: with no `DATABASE_URL` the app keeps using the local `khatalens.db` file and needs no login.

---

## 1. Create the database on Neon

1. Go to **https://console.neon.tech** and sign up (Google or GitHub login is fine).
2. **Create project.** Name it `khatalens` and leave the Postgres version as the default.
   For the **region**, pick one in the **US** (e.g. *US East*). Streamlit Cloud's servers are in the US, and a database close to the app makes every page faster. Your users' location doesn't matter here.
3. On the project dashboard click **Connect**.
   - Turn **Connection pooling** ON. The host name then contains `-pooler`.
   - Copy the connection string. It looks like
     `postgresql://neondb_owner:xxxx@ep-....-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require`
   - Keep it secret: it includes the database password.

You don't need to create any tables. The app creates all of them (the udhaar `entries` and the shop tables: products, sales, orders, expenses, customers, suppliers…) the first time it connects.

## 2. Put the code on GitHub

Streamlit Cloud deploys from a GitHub repository.

1. Create a **private** repository on github.com, e.g. `khatalens`. Don't add a README, since the project has one.
2. Upload the project. The easiest way on Windows is **GitHub Desktop**: *File → Add local repository →* choose the `khatalens` folder → *Publish repository* (keep "private" ticked).
   Or with Git in PowerShell, inside the `khatalens` folder:
   ```powershell
   git init
   git add .
   git commit -m "Digital Hisaab Kitaab"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/khatalens.git
   git push -u origin main
   ```
3. On GitHub, check that **`.env`, `khatalens.db` and `.streamlit/secrets.toml` are NOT in the repository**. `.gitignore` keeps them out; if you see one there, delete it from GitHub and create a new Gemini key.

## 3. Deploy on Streamlit Community Cloud

1. Go to **https://share.streamlit.io** and sign in with GitHub. Allow it to see your private repositories when asked.
2. Click **Create app → Deploy a public app from GitHub**:
   - Repository: `YOUR-USERNAME/khatalens`
   - Branch: `main`
   - Main file path: `app.py`
   - App URL: choose something like `khatalens`
3. Open **Advanced settings**:
   - Python version: **3.12**
   - **Secrets**: paste the contents of `.streamlit/secrets.toml.example` and fill in your real values:
     ```toml
     GEMINI_API_KEY = "your-gemini-key"
     DATABASE_URL = "postgresql://neondb_owner:...-pooler....neon.tech/neondb?sslmode=require"

     [shops.madina]
     name = "Madina Store"
     password = "a-long-password"
     ```
4. Click **Deploy**. The first build takes a few minutes while it installs `requirements.txt`.

## 4. Check it works

1. Open the app link. You should see the **sign-in screen**. Sign in with shop ID `madina` and your password.
2. **⚙️ Settings → Data** should show **🟢 Storage: Neon Postgres (ep-…)**.
3. Sidebar → **🤖 AI settings** should say *AI connected* and *Key provided by the app's settings*.
4. On the first screen choose the shop type (tick the demo box to try it), or use **⚙️ Settings → Load full shop demo**. Open **Credit book**, then refresh the browser page: the data is still there.
5. In Neon → **SQL Editor** you can see the rows:
   ```sql
   SELECT shop_id, customer_name, entry_type, amount, date FROM entries ORDER BY id DESC LIMIT 20;
   ```

## Adding shops and changing passwords

Edit **Settings → Secrets** in Streamlit Cloud and add a block:
```toml
[shops.esha_boutique]
name = "Esha Boutique"
password = "another-long-password"
```
Save, and the app restarts on its own. Each shop sees only its own customers. Changing a password is the same edit.

## Distributor accounts (optional)

A distributor signs in on the same screen and sees **totals** for the shops it supplies: sales and profit in the last 30 days (and the change on the month before), stock value and items running low, udhaar in the market and how much is older than 60 days, and which shops to visit first. It never sees customer names or single bills. Add a block to Secrets:
```toml
[distributors.rehman_traders]
name = "Rehman Traders"
password = "a-long-password"
shops = ["madina", "esha_boutique"]   # shop IDs from the [shops.…] blocks
```
On your laptop, without sign-in, use the sidebar switch **View as → 🚚 Distributor** and **Load demo network** to try it.

## Good to know

- **The app link is public**, but the sign-in screen protects the data. Use long passwords, and give each team member or shop their own.
- **Sleeping app:** free Streamlit apps go to sleep when nobody uses them. The first visit wakes them, which takes a minute or so. Open the link a few minutes before your presentation.
- **Neon also sleeps** when idle. The first request after a pause can take a few seconds.
- **Updating the app:** push changes to GitHub (GitHub Desktop: *Commit → Push*). Streamlit Cloud redeploys automatically.
- **Pasting a key in the app is disabled online**, because a key pasted on a shared server would be used by every visitor. The key lives only in Secrets.
- **Test against Neon from your laptop (optional):** save your secrets as `.streamlit/secrets.toml` in the project folder and run `streamlit run app.py`. Delete that file afterwards, or at least never commit it.
- **Privacy for the report:** customer names and phone numbers now sit in a cloud database (Neon) and pass through Google (Gemini). Say so in your ethics section, and use demo or blurred data in presentations.
