# How to Use QuantLab

This guide walks through a complete quantitative research workflow in **QuantLab v0.3.0**.

---

## 1. Register a Strategy (`Strategy Library`)

1. Click **+ Add Strategy** in the sidebar (or visit `/strategies/new`).
2. Keep the auto-generated **Strategy ID** (e.g., `STR-003`) or enter your own unique code.
3. Fill in:
   - **Name** (e.g., *Bollinger Mean Reversion*)
   - **Strategy Type** (Trend Following, Mean Reversion, Breakout, etc.)
   - **Lifecycle Status** (start with `DISCOVERED`)
   - **Instruments & Timeframes** (e.g., `EURUSD, XAUUSD` and `H4, D1`)
   - **Summary & Core Hypothesis** (why the edge should exist)
4. Optionally add the **Original Source** (book, paper, YouTube video, GitHub repo) and initial **Trading Rules** (`ENTRY`, `EXIT`, `RISK`, `FILTER`, `POSITION_SIZING`).
5. Click **Create Strategy**.

On the **Strategy Detail** page, you can add or remove rules, add sources, attach quick research notes, edit metadata, or archive/restore the strategy without deleting its linked history.

---

## 2. Create Experiments & Compare Against Baseline (`Experiment Manager`)

1. Open a strategy and click **+ New Experiment** (or visit `/experiments/new`).
2. Mark your unmodified reference test as **Baseline Experiment**.
3. Add **Parameters** (e.g., `entry_window = 20`, `exit_window = 10`, `atr_stop_mult = 2.0`).
4. For your next variant, create another experiment under the same strategy with modified parameters (e.g., `exit_window = 15`, `trend_ema = 200`).
5. Open the variant experiment page to see an automatic **Comparison vs Baseline** table highlighting `unchanged`, `changed`, `added`, and `removed` parameters.
6. Record your **Conclusion / Findings**—even when an experiment fails—so you never repeat dead ends.

---

## 3. Record Backtests & Import `backtesting.py` Stats (`Backtest Manager`)

1. Visit **Backtest Manager** → **+ Record Backtest** (or click **+ Record Backtest** directly inside an experiment).
2. Select the linked **Experiment**, **Instrument**, **Timeframe**, and testing period (`YYYY-MM-DD`).
3. **Optional — Import `backtesting.py` statistics:**
   In Python, after running `stats = bt.run()`, export the dictionary:
   ```python
   import json
   print(json.dumps({k: float(v) for k, v in stats.items() if isinstance(v, (int, float))}))
   ```
   Paste that JSON into **Import `backtesting.py` Statistics**. QuantLab automatically extracts `Return`, `Max Drawdown`, `Win Rate`, `Profit Factor`, `Sharpe Ratio`, `Expectancy`, `Avg Trade`, and `# Trades`.
4. **Optional — Equity Curve JSON** (enables interactive Plotly.js charts):
   ```json
   [
     {"date": "2024-01-01", "equity": 10000},
     {"date": "2024-06-01", "equity": 11250},
     {"date": "2024-12-31", "equity": 12800}
   ]
   ```
5. **Optional — Trades JSON:**
   ```json
   [
     {"entry_date": "2024-01-12", "exit_date": "2024-02-09", "side": "LONG", "return_pct": 2.45, "pnl": 245.0}
   ]
   ```
6. Click **Save Backtest**. You'll see metric cards, equity curve, drawdown chart, and trade log.

---

## 4. Compare Multiple Runs (`Analytics & Compare`)

1. Open **Analytics & Compare** (`/analytics`).
2. Filter by **Strategy** or **Instrument**.
3. Check the backtest runs you want to compare and click **Update Comparison**.
4. Inspect the **Side-by-Side Metrics** table, **Normalized Return (%)** chart, and **Drawdown Comparison (%)** chart.

---

## 5. Document Learnings (`Research Journal`)

1. Open **Research Journal** (`/journal`).
2. Use the form on the right to record:
   - `General` notes
   - `Observation`
   - `Lesson Learned`
   - `Research Question`
3. Optionally link each entry to a **Strategy** and/or **Experiment**.
4. Search or filter by note type and strategy at any time.

---

## 6. Save Reusable Code & References (`Code & Resources`)

1. Open **Code & Resources** (`/resources`).
2. Store reusable Python snippets, indicator functions, risk management helpers, SSRN papers, books, tutorials, and GitHub repositories with tags and notes.

---

## 7. Backup, Export & Validate Data (`Settings & Data`)

1. Open **Settings & Data** (`/settings`).
2. **Download SQLite Backup (`.db`)** to save a full copy of `instance/quantlab.db`.
3. **Export CSV** for Strategies, Experiments, or Backtests to analyze in Excel or pandas.
4. Review the **Data Validation Check** to spot:
   - Active strategies missing trading rules.
   - Active strategies missing a core hypothesis.
   - Completed experiments missing recorded conclusions.
