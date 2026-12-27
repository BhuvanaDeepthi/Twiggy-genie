# Twiggy Genie

A local food discovery and ordering application built from the supplied Twiggy dataset. Browse restaurants, manage a cart, preview and confirm an order, and follow its simulated delivery status. An optional Gemini assistant uses the same commerce operations exposed through MCP.

## Run locally

Requirements are Python 3.12 and Node.js 20.19+ or 22.12+.

From the project root in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m backend.seed
```

Start the API and MCP endpoint in one terminal:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Start the web app in another terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). The API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). The API also seeds the catalog on startup, so the separate seed command is optional.

## Deploy on Render

Create a Python Web Service from this repository with the root directory left blank.

Build command

```bash
pip install -r requirements.txt && cd frontend && npm ci && npm run build
```

Start command

```bash
uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

Set GEMINI_API_KEY and GEMINI_MODEL in the Render environment. The web interface is served at /, API documentation at /docs, and MCP at /mcp. The SQLite database is local to the service instance and may be lost on redeploy. The app currently has a shared local profile and cart, so it is suitable only for a limited demonstration.

## Configuration

Edit `.env` in the project root. `GEMINI_API_KEY` enables the chat assistant. Without it, browsing and ordering remain available and chat displays a configuration message. `GEMINI_MODEL` selects the model and defaults to `gemini-3.5-flash-lite`. `ORDER_STAGE_SECONDS` controls the simulated time between delivery stages and defaults to 30. Set `TWIGGY_DB` in the process environment to use a different SQLite file.

## Dataset

The original six files are in `dataset/`. The JSON files seed 120 restaurants and 3,000 dishes across Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune. Original IDs are retained. CSV files and the dataset README are included for reference. `intents.json` contains 40 evaluation cases.

## MCP Inspector

With the backend running, launch Inspector in a separate terminal:

```powershell
npx @modelcontextprotocol/inspector
```

In Inspector select Streamable HTTP and enter `http://127.0.0.1:8000/mcp`. Connect and list tools. The eight operations are `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order` and `cancel_order`.

An MCP client that supports a Streamable HTTP URL can use the same endpoint while the backend is running. Client configuration varies by version. This local build does not provide authenticated remote access.

## Tests and evaluation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\evaluate.py
Set-Location frontend
npm run build
```

The evaluator starts a temporary backend and connects through the official MCP client. It runs all 40 sample cases using deterministic rules and writes `reports/evaluation.json`. It checks a subset of the expected outcomes and food constraints. It does not evaluate Gemini responses, conversational behavior, or model costs. Results are printed on completion.

The local run recorded 34 of 40 cases passing and zero detected food-constraint violations. These figures describe the limited deterministic checks, and do not establish conversational accuracy. Five backend tests passed, including a simulated Gemini tool conversation.

## Features and limitations

- React and Vite interface with restaurant search, menu browsing, food profile, cart controls, order preview and status history.
- FastAPI, Pydantic, SQLAlchemy and SQLite backend with shared commerce operations and an official Python MCP adapter.
- Diet, listed allergens, budget, restaurant opening hours and delivery estimates are checked in the commerce workflow. A listed allergen set cannot establish real-world allergy safety. Confirm ingredients and cross-contact with the restaurant.
- Orders require a short-lived preview and explicit confirmation in the web interface. The simulator advances status based on elapsed time.
- The application currently has one local profile and cart. Signup, login, bearer authentication, evaluation tokens and per-user isolation are not implemented. It is unsuitable for public or multi-user deployment.
- Chat streams text and tool traces. Live Gemini responses were verified for three sample prompts using the configured model. Conversational cart replacement remains incomplete. Gemini requires a configured key.
- The deterministic evaluator does not cover every intent detail. No model token or cost measurements are available.

## Project layout

```text
backend/       FastAPI routes, commerce, MCP adapter, Gemini adapter and seed command
frontend/      React application and Vite configuration
dataset/       Original dataset files
scripts/       Evaluation runner
tests/         Backend tests
```

See `ARCHITECTURE.md` for the request flow.
