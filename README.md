# Doctrine & Covenants Search Tool

A Flask web app for searching Doctrine and Covenants + Pearl of Great Price content (based on the filtered corpus file in this repo).

## Run locally

```bash
cd "/home/eliblattner/Documents/D&C_proj"
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
./start.sh
```

## Deploy on Render

### Option A: One-click via `render.yaml` (Blueprint)
1. Push this folder to a GitHub repo.
2. In Render, choose **New +** → **Blueprint**.
3. Select your repo.
4. Render reads `render.yaml` and creates the web service.

### Option B: Manual Web Service
1. In Render, choose **New +** → **Web Service**.
2. Connect your repo.
3. Set:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120`
4. Deploy.

## Domain and access

After deploy, Render gives you a public URL (`https://...onrender.com`) that works from any network.
You can later attach your own custom domain in Render settings.

## Notes

- Free tiers may sleep when idle and policies can change.
- Check your source text licensing/copyright permissions before public release.
