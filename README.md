# MarketMind AI

MarketMind AI is a mobile-first Indian equity quantitative research platform. It provides ranking, intraday/swing analysis, risk calculations, signal tracking, synthetic demo data, live Angel One historical-candle requests, and an honest no-opportunity state. It is **paper research only** and never places, modifies or cancels orders.

The frontend is an installable Progressive Web App (PWA), but installation is optional: users can open the HTTPS link and continue in their browser without downloading anything. The first-open disclaimer makes this clear. An optional **Install app** control is available on the login and dashboard screens; on Android Chrome it opens the native prompt when supported, otherwise it shows the browser's **Install app** / **Add to Home screen** steps.

## Architecture

- `backend/`: FastAPI REST/WebSocket API, SQLite/PostgreSQL SQLAlchemy models, quant engine and scanner services.
- `frontend/`: React/Vite/TypeScript mobile-first dashboard.
- `worker/`: persistent background scanner process.
- `scripts/`: database initialization and provider/model helpers.
- `docs/`: architecture and model documentation.

## Windows 11 installation

```powershell
cd "C:\programming\trading\Marketmind AI\marketmind_ai"

py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
# Optional only if adding/training ML models:
pip install -r backend\requirements-ml.txt

Copy-Item backend\.env.example backend\.env
cd frontend
npm install
npm run build
```

## Start the application

Backend:

```powershell
cd "C:\programming\trading\Marketmind AI\marketmind_ai"
.venv\Scripts\Activate.ps1
cd backend
python run.py
```

Frontend:

```powershell
cd "C:\programming\trading\Marketmind AI\marketmind_ai\frontend"
npm run dev
```

Open `http://localhost:5173`.

Scanner worker:

```powershell
cd "C:\programming\trading\Marketmind AI\marketmind_ai"
.venv\Scripts\Activate.ps1
python worker\scanner_worker.py
```

## Database

SQLite is the default development database. Initialize PostgreSQL by setting `DATABASE_URL`, for example:

```text
DATABASE_URL=postgresql+psycopg://user:password@host:5432/marketmind
```

Initialize:

```powershell
python scripts\initialize_database.py
```

## Demo and live modes

Demo mode is explicit and uses labelled synthetic OHLCV data. It must never be presented as live:

```text
DATA_MODE=demo
```

Live mode requires Angel One credentials:

```text
DATA_MODE=live
ANGEL_API_KEY=
ANGEL_CLIENT_CODE=
ANGEL_PASSWORD=
ANGEL_TOTP_SECRET=
```

Never commit `backend/.env`.

## Angel One setup

1. Obtain SmartAPI credentials and ensure market-data API permissions are enabled.
2. Add only market-data credentials to `backend/.env`.
3. Set `DATA_MODE=live`.
4. Update [nse_universe.csv](config/nse_universe.csv) if needed.
5. Download the instrument master with `python scripts\download_instruments.py`.
6. Live scanner and stock history endpoints use Angel One candles; only symbols in `config/nse_universe.csv` are scanned by default.
7. Index widgets and a live quote WebSocket are not wired into the live dashboard yet; the UI labels this rather than substituting demo values.
8. The provider intentionally performs no order actions.

## Telegram setup

Create a bot with BotFather and obtain a chat ID, then set:

```text
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
```

## Tests

```powershell
cd backend
python -m pytest -q
```

## Local Docker development

```powershell
docker compose up --build
```

## Production deployment and Android installation

This deployment uses a Linux VPS with Docker, a public domain, and automatic HTTPS from Caddy. Point the domain's DNS A/AAAA records to the VPS and allow inbound TCP ports 80 and 443 (and UDP 443). The API and PostgreSQL are not exposed directly to the internet; the browser reaches them through same-origin Nginx routing.

1. Copy the project to the VPS.
2. Create the production environment file and a long random database password:

```bash
cp .env.production.example .env.production
nano .env.production
```

Set `DOMAIN` and `POSTGRES_PASSWORD`. Put Angel One credentials in `backend/.env`, set `DATA_MODE=live`, and ensure the file is readable only by the deployment user:

```bash
cp backend/.env.example backend/.env
nano backend/.env
chmod 600 .env.production backend/.env
```

Transfer the Angel One API key, client code, PIN/password and TOTP secret into that server-side env file using a secure method. Never add either env file to source control.

3. Build and start the HTTPS app, API and database:

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build
```

4. Download the NSE/Angel instrument master into its persistent volume:

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml exec backend python scripts/download_instruments.py
```

5. Open `https://YOUR_DOMAIN` on Android in Chrome. Use the visible **Install app** prompt, or Chrome menu → **Install app** / **Add to Home screen**. The app shell can load offline; market APIs intentionally require an online connection.

Update deployment:

```bash
git pull
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build
```

Back up Docker volumes `postgres-data`, `backend-data`, `caddy-data` and keep both env files outside source control. Do not expose port 8000 or 5432 publicly.

## Separate frontend/backend hosts

### Fully free personal setup (on-demand; not always-on)

The PWA can be hosted on Vercel Free, the FastAPI API on Render Free, and PostgreSQL on Supabase Free. This does not require your laptop to stay on, but the free Render API sleeps while idle, so the first mobile request may take a while to wake it. The Supabase free database may pause under inactivity/plan rules. Free tiers and eligibility can change.

1. Create a **private** GitHub repository and push this project. `.env` files and the downloaded instrument master are ignored; do not make secrets public.
2. Deploy `frontend/` as a Vercel project. Vercel serves the HTTPS app and its same-origin API proxy; visitors do not enter a backend token.
3. Create a Supabase free project and copy its PostgreSQL connection URI for `DATABASE_URL`.
4. Create a Render Web Service from `render.yaml` (Blueprint) or connect the repository manually. Set secret environment variables in Render:
   - `DATABASE_URL`: Supabase PostgreSQL URI
   - `MARKETMIND_ACCESS_TOKEN`: a unique random token for server-to-server Vercel-to-Render authentication
   - `ANGEL_API_KEY`, `ANGEL_CLIENT_CODE`, `ANGEL_PASSWORD`, `ANGEL_TOTP_SECRET`
   - `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`: required for Telegram signal alerts
5. Wait for Render's `/api/health` check. The instrument master downloads at startup when absent. Check the `market_data` health field before using scanners.
6. In Vercel project settings, set server-side environment variables `MARKETMIND_API_URL` (the Render HTTPS origin) and `MARKETMIND_ACCESS_TOKEN` (the same value configured in Render), then redeploy. Do not prefix either variable with `VITE_`.
7. On Android, open the Vercel URL in a browser. Installation is optional; the app works directly from the page.

Generate the access token with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Configure it only in Render and Vercel server-side environment variables; visitors never see or enter it. Do not put this token or Angel One keys in Vercel build variables. Angel One keys belong only in Render's backend environment variables.

Free hosting is on-demand only: no reliable continuous scan worker, instant alerts, live WebSocket stream, or guaranteed uptime. Render sleeps while idle; the first request can take time. The scanners run when requested. Qualified live scanner results trigger a Telegram alert when the Telegram secrets above are configured; repeated signals for the same symbol and strategy are deduplicated per day. Demo results never trigger Telegram alerts. The live dashboard explicitly reports that index quotes are not connected.

The Vercel proxy exposes only the public dashboard, scanner, health, and stateless risk-calculation routes; private portfolio/settings APIs are not proxied. Keep Angel One credentials only on the backend host.

The dashboard checks the intraday scanner every five minutes while the page is open. Visitors can opt in with the bell button to receive browser notifications for newly qualified signals. Browser notifications require permission and are best-effort only while the app is active; Telegram alerts are sent by the backend when configured. Installing the app is not required.

## Deployment scope and live-data limits

Production Docker does not start the demo-only worker as a live scanner. Live index quotes, live WebSocket streaming, full NSE universe management and persistent signal outcome tracking still need implementation before treating this as a continuously operating market-monitoring service. Live stock scanning uses the configured CSV universe and historical candles, and can be manually requested through the app/API. Verify provider permissions and live responses in your Angel One account before relying on research outputs.

## Risk and probability disclaimer

Quantitative scores rank evidence; they are not probabilities or guarantees. Historical success probability is intentionally unavailable until sufficient real, chronologically validated samples exist. Use paper research only.
