# Mac Life Agent — React Frontend

Premium AI operating system UI. Runs in the browser, or as a **macOS desktop app** via Tauri.

Backend: FastAPI in parent `../` (Python). Copy `.env.example` to `.env` and set `VITE_API_URL` if needed.

## Browser dev

```bash
cd frontend
npm install
cp .env.example .env   # optional
npm run dev
```

Open http://localhost:5173

## Desktop app (Tauri)

### Full stack development

**Desktop app name:** AI Call QA Cockpit · bundle `com.zay.aicallqacockpit`

**Terminal 1 — FastAPI (optional but recommended for live data):**

```bash
cd mac-life-agent
source .venv/bin/activate
pip install -r requirements.txt
uvicorn api_server:app --host 127.0.0.1 --port 8787 --reload
```

In `frontend/.env`: `VITE_API_URL=http://127.0.0.1:8787`

**Terminal 2 — Desktop window (one command starts Vite + Tauri):**

```bash
cd frontend
npm install
npm run tauri:dev
```

- Window title: **Mac Life Agent**
- If FastAPI is running → live workspaces & approvals
- If FastAPI is down → **demo/offline mode** (mock data, banner shown)

### Build macOS `.app`

```bash
cd frontend
npm run build
npm run tauri:build
```

Bundle output (typical):

`src-tauri/target/release/bundle/macos/Mac Life Agent.app`

Requires [Rust](https://rustup.rs/) and Xcode command-line tools on macOS.

## Scripts

| Script | Description |
|--------|-------------|
| `npm run dev` | Vite dev server only |
| `npm run build` | Production frontend build → `dist/` |
| `npm run tauri:dev` | Desktop app + hot reload |
| `npm run tauri:build` | Release `.app` / installers |

## Stack

- React 18 + Vite 5
- Tailwind CSS 3
- Framer Motion
- lucide-react
- Tauri 2 (desktop shell)

## Environment

```bash
# frontend/.env
VITE_API_URL=http://localhost:8000
```

## Legacy Streamlit

The Streamlit UI in `../app.py` is unchanged. Use React + Tauri as the primary desktop experience.
