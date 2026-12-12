# MY WEALTH AI — PERSONAL FINANCIAL INTELLIGENCE SYSTEM

A private, single-owner, beginner-friendly financial intelligence command center built with **Next.js + TypeScript + Tailwind CSS (PWA)** and **Python + FastAPI + NumPy/Pandas + LangGraph + SQLAlchemy (PostgreSQL / SQLite)**.

> **Safety First:** MY WEALTH AI never promises guaranteed returns or zero loss, never invents fake live market prices when offline, never executes real financial trades automatically, and permanently locks signup once the single authorized owner registers.

---

## Key Features

- **Owner-Only Security:** Single-owner registration (subsequent signups return `403 Forbidden`), PBKDF2-SHA256 hashed strong passwords & 6-digit PIN, WebAuthn Fingerprint/Face ID unlock, automatic inactivity & background-tab lock, progressive brute-force lockout, one-time cryptographic recovery codes, device session revocation, Fernet AES encrypted private notes, security audit logs, JSON export, and full vault deletion.
- **Three Complete Languages:** Hindi (`हिंदी` — default), Marathi (`मराठी`), and English, switchable anytime, with browser Voice Input and Text-to-Speech where supported.
- **Deterministic Financial Calculation Engine:** SIP, Step-Up SIP, Compound & Simple Interest, CAGR, XIRR, Profit & Loss, Asset Allocation, Portfolio Overlap Detection, Inflation Impact, Indian Capital Gains Tax Estimator, Risk Metrics (Volatility, Sharpe Ratio, Max Drawdown), Retirement Projection, Goal Planning, Emergency Fund Check, and Historical Backtesting.
- **10 Specialist AI Agents & 9-Gate Central Decision Engine:** Coordinates 10 specialized modules via LangGraph (with optional free local Ollama enrichment) and runs all recommendations through 9 safety gates where critical safety failures veto positive majority votes.
- **19 Dashboard Sections:** Home Dashboard, My Wealth, My Financial Profile, Stock Market, Mutual Funds (AMFI), SIP Manager, Portfolio, AI Research, Risk Protection Center, Future Wealth Planner, Market Intelligence, Fraud Detection Center, AI Expert Room, Paper Trading, Financial Education, Reports, Notifications, Security Settings, and Language Settings.

---

## Beginner-Friendly Setup Instructions

### 1. Prerequisites
- **Python 3.11+** (tested on Python 3.14)
- **Node.js 20+** and **npm**
- *(Optional)* **PostgreSQL 16** via Docker (`docker compose up -d`) — if omitted, the app uses a local encrypted-field SQLite database (`backend/my_wealth_ai.db`) automatically.

### 2. Backend Setup (FastAPI + Calculation Engine)

```powershell
cd "c:\Users\Admin\Documents\MY WEALTH AI\backend"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

*(Optional)* Edit `backend\.env` to set fixed `JWT_SECRET_KEY`, `FIELD_ENCRYPTION_KEY`, PostgreSQL `DATABASE_URL`, or a local `OLLAMA_BASE_URL="http://localhost:11434"`. Never commit `.env` to Git.

Start the backend server:
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Frontend Setup (Next.js PWA)

Open a second terminal:
```powershell
cd "c:\Users\Admin\Documents\MY WEALTH AI\frontend"
npm install
npm run dev
```

Open **http://localhost:3000** in your desktop or Android mobile browser. On first launch:
1. Pick your language (`हिंदी`, `मराठी`, or `English`).
2. Register your single owner account and 6-digit PIN.
3. **Write down your 6 one-time recovery codes offline** — they are shown only once.

---

## Running Tests

### Backend Tests (Pytest)
```powershell
cd "c:\Users\Admin\Documents\MY WEALTH AI"
backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```

### Frontend Tests (Vitest + Production Build)
```powershell
cd "c:\Users\Admin\Documents\MY WEALTH AI\frontend"
npm test
npm run build
```

---

## Limitations & Free-First Policy
- **Live Market Quotes & AMFI NAV:** Uses free public endpoints (AMFI `NAVAll.txt` and public exchange chart feed). When offline or rate-limited, live lookups return `UNAVAILABLE` and never fabricate live quotes; educational exploration and Paper Trading use clearly labeled `DEMO_EDUCATIONAL` reference prices.
- **No Paid AI Keys Required:** All 10 Specialist Agents and 9 Decision Gates run 100% deterministically and locally with zero paid subscriptions. You can optionally connect a free local Ollama model in `backend/.env`.
