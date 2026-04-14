# ClearEats Ultimate

A Flask demo web app styled closer to an Uber Eats / DoorDash-style marketplace, with:
- animated restaurant cards
- filter bar
- promo banner
- cart drawer
- premium local food illustrations
- login / signup
- order history
- admin dashboard
- dark / light mode
- floating AI chat widget

## Chat widget features in this build
- local file attachment UI
- image / video / audio preview in browser
- simple calculator via chat input
- browser screen sharing
- screenshot capture from the active shared-screen preview

## Important limitations
This is still a demo web app. The following are **UI / browser-level features**, not full production collaboration tools:
- attachments are previewed locally in the browser; the backend does not automatically parse file contents
- images / audio / video are not uploaded to AI for analysis in this build
- screenshot capture works from the currently shared screen preview
- live co-browsing / live calls / webcam conferencing are not implemented
- the chat uses text requests only; add `OPENAI_API_KEY` to enable live AI text replies

## Run locally

```bash
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
python run.py
```

Open:
`http://127.0.0.1:5000`

## Enable AI chat
Edit `.env`:

```env
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-5.4-mini
```

Restart the server after editing `.env`.

## Seed admin
By default, `/seed-admin` is disabled for safety.

Enable it only in local development by setting:

```env
ALLOW_SEED_ADMIN_ROUTE=true
SEED_ADMIN_EMAIL=admin@cleareats.local
SEED_ADMIN_PASSWORD=your_local_dev_password
```

Then restart and visit:
`http://127.0.0.1:5000/seed-admin`

Do not enable this route in public/staging/production environments.
