import ast
import json
from app.models import Backtest, Experiment

# Mapping from backtesting.py stat keys to normalized (metric_name, unit)
BACKTESTING_PY_KEY_MAP = {
    "Return [%]": ("Return", "%"),
    "Buy & Hold Return [%]": ("Buy & Hold Return", "%"),
    "Return (Ann.) [%]": ("Annual Return", "%"),
    "Volatility (Ann.) [%]": ("Annual Volatility", "%"),
    "Sharpe Ratio": ("Sharpe Ratio", ""),
    "Sortino Ratio": ("Sortino Ratio", ""),
    "Calmar Ratio": ("Calmar Ratio", ""),
    "Max. Drawdown [%]": ("Max Drawdown", "%"),
    "Avg. Drawdown [%]": ("Avg Drawdown", "%"),
    "Win Rate [%]": ("Win Rate", "%"),
    "Best Trade [%]": ("Best Trade", "%"),
    "Worst Trade [%]": ("Worst Trade", "%"),
    "Avg. Trade [%]": ("Avg Trade", "%"),
    "Profit Factor": ("Profit Factor", ""),
    "Expectancy [%]": ("Expectancy", "%"),
    "SQN": ("SQN", ""),
    "Exposure Time [%]": ("Exposure Time", "%"),
    "Equity Final [$]": ("Final Equity", "$"),
    "Equity Peak [$]": ("Peak Equity", "$"),
}


def parse_backtesting_py_stats(raw_text: str):
    """Parse JSON or Python dict text from backtesting.py stats.

    Returns (metrics_list, trade_count) where metrics_list is a list of
    {"name": str, "value": float, "unit": str}.
    """
    text = (raw_text or "").strip()
    if not text:
        return [], None

    data = None
    try:
        data = json.loads(text)
    except ValueError:
        try:
            data = ast.literal_eval(text)
        except (ValueError, SyntaxError) as exc:
            raise ValueError(f"Could not parse statistics as JSON or Python dict: {exc}")

    if not isinstance(data, dict):
        raise ValueError("Statistics input must be a JSON object or Python dict.")

    trade_count = None
    if "# Trades" in data:
        try:
            trade_count = int(float(data["# Trades"]))
        except (ValueError, TypeError):
            trade_count = None

    metrics = []
    for key, val in data.items():
        if key in BACKTESTING_PY_KEY_MAP:
            name, unit = BACKTESTING_PY_KEY_MAP[key]
            try:
                num = round(float(val), 4)
            except (ValueError, TypeError):
                continue
            metrics.append({"name": name, "value": num, "unit": unit})

    return metrics, trade_count


def search_backtests(strategy_id=None, experiment_id=None, instrument: str = ""):
    q = Backtest.query.join(Experiment)
    if strategy_id:
        q = q.filter(Experiment.strategy_id == strategy_id)
    if experiment_id:
        q = q.filter(Backtest.experiment_id == experiment_id)
    if instrument:
        q = q.filter(Backtest.instrument.ilike(f"%{instrument.strip()}%"))
    return q.order_by(Backtest.created_at.desc()).all()


def build_comparison_payload(backtests):
    """Build JSON-serializable series for Plotly.js comparison charts."""
    equity_series = []
    drawdown_series = []
    for bt in backtests:
        label = f"{bt.experiment.strategy.code} / {bt.experiment.code} ({bt.instrument} {bt.timeframe})"
        curve = bt.equity_curve()
        if curve:
            start_eq = float(curve[0].get("equity", bt.initial_capital or 10000.0)) or 1.0
            equity_series.append(
                {
                    "id": bt.id,
                    "label": label,
                    "dates": [p.get("date", "") for p in curve],
                    "equity": [round(float(p.get("equity", 0)), 2) for p in curve],
                    "normalized": [
                        round((float(p.get("equity", 0)) / start_eq - 1.0) * 100.0, 2)
                        for p in curve
                    ],
                }
            )
            dd = bt.drawdown_series()
            drawdown_series.append(
                {
                    "id": bt.id,
                    "label": label,
                    "dates": [p["date"] for p in dd],
                    "drawdown": [p["drawdown"] for p in dd],
                }
            )
    return {
        "equity_series": equity_series,
        "drawdown_series": drawdown_series,
    }
