import json
from datetime import datetime, timezone
from app.models import db


def _utcnow():
    return datetime.now(timezone.utc)


class Backtest(db.Model):
    """Stores an individual backtest run linked to an experiment."""

    __tablename__ = "backtests"

    id = db.Column(db.Integer, primary_key=True)
    experiment_id = db.Column(db.Integer, db.ForeignKey("experiments.id"), nullable=False, index=True)
    instrument = db.Column(db.String(64), nullable=False)
    timeframe = db.Column(db.String(32), nullable=False)
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    initial_capital = db.Column(db.Float, nullable=True, default=10000.0)
    trade_count = db.Column(db.Integer, nullable=True)
    equity_curve_json = db.Column(db.Text, nullable=True)  # JSON list of {"date": "...", "equity": 10000.0}
    trades_json = db.Column(db.Text, nullable=True)        # JSON list of trade dicts
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    experiment = db.relationship("Experiment", back_populates="backtests")
    metrics = db.relationship(
        "BacktestMetric",
        back_populates="backtest",
        cascade="all, delete-orphan",
        order_by="BacktestMetric.name",
    )

    def metrics_map(self):
        return {m.name: m for m in self.metrics}

    def metric_value(self, name: str, default=None):
        m = self.metrics_map().get(name)
        return m.value if m is not None else default

    def equity_curve(self):
        if not self.equity_curve_json:
            return []
        try:
            data = json.loads(self.equity_curve_json)
            return data if isinstance(data, list) else []
        except (ValueError, TypeError):
            return []

    def trades(self):
        if not self.trades_json:
            return []
        try:
            data = json.loads(self.trades_json)
            return data if isinstance(data, list) else []
        except (ValueError, TypeError):
            return []

    def drawdown_series(self):
        curve = self.equity_curve()
        if not curve:
            return []
        peak = None
        dd = []
        for point in curve:
            eq = float(point.get("equity", 0))
            if peak is None or eq > peak:
                peak = eq
            pct = ((eq - peak) / peak * 100.0) if peak and peak > 0 else 0.0
            dd.append({"date": point.get("date", ""), "drawdown": round(pct, 2)})
        return dd

    def __repr__(self):
        return f"<Backtest {self.id} ({self.instrument} {self.timeframe})>"


class BacktestMetric(db.Model):
    __tablename__ = "backtest_metrics"

    id = db.Column(db.Integer, primary_key=True)
    backtest_id = db.Column(db.Integer, db.ForeignKey("backtests.id"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    value = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(24), default="")

    backtest = db.relationship("Backtest", back_populates="metrics")

    def __repr__(self):
        return f"<BacktestMetric {self.name}={self.value}{self.unit}>"
