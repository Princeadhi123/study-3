# Hosting the educator review app (Streamlit Community Cloud + Supabase)

This replaces the zip package: reviewers open a link, enter a personal access
code, and their answers are saved in a Supabase Postgres database. You (the
researcher) download everyone's responses from the app.

The same code still runs locally exactly as before: with no secrets
configured it shows the reviewer dropdown and saves to local SQLite.

## 1. Supabase (database)

1. Go to <https://supabase.com>, sign in, **New project**.
   - Region: pick an EU region (e.g. Stockholm / Frankfurt).
   - Set a database password and keep it (a password manager is ideal).
2. When the project is ready, click **Connect** (top bar) and copy the
   **Session pooler** connection string. It looks like:

   ```text
   postgresql://postgres.abcdefghijkl:[YOUR-PASSWORD]@aws-0-eu-north-1.pooler.supabase.com:5432/postgres
   ```

   Use the *pooler* string, not "Direct connection": Streamlit Cloud has no
   IPv6, and Supabase's direct connection is IPv6-only.
3. Replace `[YOUR-PASSWORD]` with your password and add `?sslmode=require`
   at the end. If the password contains characters such as `@ : / ? # %`,
   URL-encode them (e.g. `@` → `%40`), or pick a password without them.

You do not need to create any table: the app creates `educator_responses`
on first start and enables row level security on it, which blocks
Supabase's public REST API from reading it. The app connects as the database
owner, which is unaffected.

**Free-tier note:** Supabase pauses free projects after about a week without
any database activity. If reviewers pause for longer, open the Supabase
dashboard and press **Restore** before they continue.

## 2. Access codes

Make one code per reviewer, for example:

```powershell
py -c "import secrets; [print(secrets.token_urlsafe(9)) for _ in range(3)]"
```

Names must be exactly `Antti`, `Jo`, `Prince` (draft A/B order is
counterbalanced by name; the app refuses unknown names).

## 3. Streamlit Community Cloud (the URL)

1. Commit and push this repository (the packet
   `artifacts/stage2_educator_packet_v7.json` is now tracked by git).
2. Go to <https://share.streamlit.io>, sign in with GitHub, **Create app →
   Deploy a public app from GitHub**.
   - Repository: `Princeadhi123/study-3`, branch `master`
   - Main file path: `educator_review_app.py` (a small launcher at the repo
     root; Streamlit Cloud cannot handle the space in `learning path maths`)
   - App URL: choose a subdomain, e.g. `study3-educator-review`
3. Open **Advanced settings**:
   - Python version: **3.13**
   - Secrets: paste the block below, with your values filled in.

   ```toml
   database_url = "postgresql://postgres.abcdefghijkl:PASSWORD@aws-0-eu-north-1.pooler.supabase.com:5432/postgres?sslmode=require"
   admins = ["Prince"]

   [reviewer_codes]
   Antti = "code-for-antti"
   Jo = "code-for-jo"
   Prince = "code-for-prince"
   ```

4. **Deploy**. Streamlit installs the repo-root `requirements.txt`
   (Streamlit + psycopg).

Secrets can be changed later under the app's **Settings → Secrets**; the
app restarts with the new values.

## 4. Check it before sending the link

1. Open the URL, sign in with *your* code, save an answer on one case.
2. In Supabase → **Table Editor → educator_responses**, the row should be
   there.
3. In the app sidebar, **Researcher export → Download all reviewers'
   responses** gives one JSON with every reviewer's answers (same per-case
   structure as the old per-reviewer export).
4. Send each reviewer the link, their own code, and
   `REVIEWER_GUIDE_ONLINE.md`.

## Good to know

- **The repository is public**, so the packet in it is downloadable from
  GitHub by anyone. The access codes protect the app and the responses, not
  the packet file itself.
- Streamlit Cloud puts apps to sleep after a period without visitors; the
  first visitor then sees a "wake up" button and waits about a minute.
- Every push to `master` redeploys the app. If you rebuild the packet or edit
  `educator_study_rubric.py`, commit both together: the app refuses a packet
  whose `rubric_sha256` does not match the rubric file.
- Reviewers who already started in the zip version have their progress only
  on their own computers. Ask them for their "Download responses JSON" file
  so you can merge it with the online responses.
- Run locally against Supabase for testing by setting the environment
  variable `STUDY3_EDUCATOR_DATABASE_URL`, or by putting the same secrets in
  `.streamlit/secrets.toml` in the folder you start Streamlit from (that
  file is git-ignored).
