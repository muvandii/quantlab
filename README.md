# QuantLab v0.3.0

Local-first **Quantitative Trading Research Management System** built with **Flask**, **SQLite**, **SQLAlchemy**, and **Plotly.js**.

QuantLab helps individual quantitative traders and strategy researchers manage the full lifecycle of a trading strategy—from discovery to documented rules, experiments, backtest analysis, and research notes—without losing unsuccessful experiments.

---

## Documentation

- **[How to Use QuantLab](docs/HOW_TO_USE.md)** — Complete walkthrough of all 8 modules and daily research workflow.
- **[Hosting & Local Setup Guide](docs/HOSTING.md)** — Running locally, production WSGI hosting with Gunicorn, Nginx reverse proxy, and Docker.

---

## Modules Included (v0.3.0)

| # | Module | Route | Phase | Description |
|---|--------|-------|-------|-------------|
| 01 | **Dashboard** | `/` | MVP | Overview of strategies, lifecycle status counts, experiments, backtests, and recent activity. |
| 02 | **Strategy Library** | `/strategies` | MVP | Create, edit, archive/restore, search, filter, and sort strategies with unique IDs (`STR-001`, ...), trading rules, sources, and notes. |
| 03 | **Experiment Manager** | `/experiments` | MVP | Link experiments (`EXP-001`, ...) to strategies, record hypotheses, parameters, conclusions, and compare variants against a baseline. |
| 04 | **Backtest Manager** | `/backtests` | P2 | Record backtest runs, import `backtesting.py` statistics JSON/dict, attach equity curves & trade logs, and view Plotly.js charts. |
| 05 | **Analytics & Compare** | `/analytics` | P2 | Compare multiple backtest runs side-by-side with overlaid normalized return (%) and drawdown (%) Plotly.js charts. |
| 06 | **Research Journal** | `/journal` | P3 | Standalone or strategy/experiment-linked observations, lessons learned, and research questions. |
| 07 | **Code & Resources** | `/resources` | P3 | Reusable indicator library, risk functions, Python snippets, SSRN papers, books, and GitHub repos. |
| 08 | **Settings & Data** | `/settings` | P3 | SQLite `.db` backup download, CSV exports (Strategies, Experiments, Backtests), row counts, and data validation checks. |

---

## Quick Start (Run Locally)

### 1. Clone and create a virtual environment

```bash
git clone <your-repo-url>
cd quantlab
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. (Optional) Seed sample data

```bash
flask --app run seed
```

### 4. Start the application

```bash
python run.py
```

Open **`http://127.0.0.1:5000`** in your browser.

---

## Running Tests

```bash
pytest -v
```

---

## Project Structure

```text
QuantLab/
├── app/
│   ├── __init__.py          # App factory, blueprints, DB init, seed CLI
│   ├── models/              # SQLAlchemy models (strategy, experiment, backtest, research)
│   ├── routes/              # Flask blueprints for all 8 modules
│   ├── services/            # Business logic (IDs, search, baseline diff, backtesting.py parser)
│   ├── templates/           # Jinja2 HTML templates
│   └── static/              # CSS & JS assets
├── docs/
│   ├── HOW_TO_USE.md        # User guide
│   └── HOSTING.md           # Local & remote hosting guide
├── instance/
│   └── quantlab.db          # Local SQLite database (gitignored)
├── research/                # Placeholder for notebooks/research artifacts
├── tests/
│   └── test_quantlab.py     # pytest suite
├── config.py
├── run.py
├── requirements.txt
└── README.md
```

---

## Strategy Lifecycle

Every strategy moves through a defined lifecycle:

`DISCOVERED` → `DOCUMENTED` → `IMPLEMENTED` → `BACKTESTED` → `APPROVED` / `REJECTED`

> **Note:** `APPROVED` means a strategy passed your predefined research criteria for forward testing—not that it is guaranteed to be profitable.
