# Mac Life Agent

Local-first AI command center with approval-gated automation.

## Primary UI: React + Tauri desktop

The main experience is the React frontend packaged as a macOS desktop app. Streamlit (`app.py`) remains for reference but is not the primary shell.

### Full stack development

**Terminal 1 — FastAPI (loopback only):**

```bash
cd mac-life-agent
source .venv/bin/activate
pip install -r requirements.txt
uvicorn api_server:app --host 127.0.0.1 --port 8787 --reload
```

Health check: `curl http://127.0.0.1:8787/api/health`

Set `VITE_API_URL=http://127.0.0.1:8787` in `frontend/.env` (paths are under `/api/*`).

**Terminal 2 — Desktop app:**

```bash
cd frontend
npm install
npm run tauri:dev
```

### Build macOS app

```bash
cd frontend
npm install
npm run tauri:build
```

Output: `frontend/src-tauri/target/release/bundle/macos/AI Call QA Cockpit.app`

Copy to Desktop (after build):

```bash
cp -R "frontend/src-tauri/target/release/bundle/macos/AI Call QA Cockpit.app" ~/Desktop/
open ~/Desktop/"AI Call QA Cockpit.app"
```

### Desktop App / Tauri

| Item | Value |
|------|--------|
| Framework | React 18 + Vite 5 + Tauri 2 |
| Dev (UI only) | `cd frontend && npm run tauri:dev` |
| Dev (UI + API) | `./scripts/run-desktop-dev.sh` from repo root |
| Build | `cd frontend && npm run tauri:build` |
| Bundle ID | `com.zay.aicallqacockpit` |
| Window | 1400×900, resizable |

**Backend:** The desktop shell loads the Vite UI. Live data needs the Python API:

```bash
cd mac-life-agent
source .venv/bin/activate
uvicorn api_server:app --host 127.0.0.1 --port 8787
```

Set `frontend/.env` with `VITE_API_URL=http://127.0.0.1:8787`.

See [frontend/README.md](frontend/README.md) for details.

## API

`api_server.py` exposes the existing backend at `http://127.0.0.1:8787/api/*` (workspaces, settings, approvals, coding, patch plans, audit log, drafts). Route handlers live in `api/routes/` and call `db`, `approvals`, and `services` directly — no duplicate business logic. Streamlit is unchanged.

| Method | Path |
|--------|------|
| GET | `/api/health` |
| GET | `/api/dashboard` |
| GET/POST | `/api/workspaces` |
| DELETE | `/api/workspaces/{id}` |
| GET/POST/DELETE | `/api/settings/openai` |
| GET | `/api/approvals` |
| POST | `/api/approvals/{id}/approve` |
| POST | `/api/approvals/{id}/reject` |
| GET | `/api/coding/tasks` |
| POST | `/api/coding/route` |
| GET | `/api/patch-plans` |
| GET | `/api/audit-log` |
| GET | `/api/drafts` |

Approvals still run through `approve_once` — nothing executes without approval.

## Legacy Streamlit

```bash
streamlit run app.py
```

## Author

**zayzyyazy** — https://github.com/zayzyyazy
