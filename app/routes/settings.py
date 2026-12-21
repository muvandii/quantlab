import csv
import io
import os
from flask import Blueprint, Response, current_app, render_template, send_file
from app.models import (
    Strategy,
    StrategyRule,
    Source,
    Experiment,
    Backtest,
    BacktestMetric,
    ResearchNote,
    Resource,
)

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


def _run_validation():
    strategies_without_rules = [
        s.code for s in Strategy.query.filter_by(is_archived=False).all() if not s.rules
    ]
    strategies_without_hypothesis = [
        s.code
        for s in Strategy.query.filter_by(is_archived=False).all()
        if not (s.hypothesis or "").strip()
    ]
    experiments_without_conclusion = [
        e.code
        for e in Experiment.query.filter_by(is_archived=False, status="COMPLETED").all()
        if not (e.conclusion or "").strip()
    ]
    return {
        "strategies_without_rules": strategies_without_rules,
        "strategies_without_hypothesis": strategies_without_hypothesis,
        "experiments_without_conclusion": experiments_without_conclusion,
    }


@settings_bp.route("/")
def index():
    counts = {
        "Strategies": Strategy.query.count(),
        "Trading Rules": StrategyRule.query.count(),
        "Sources": Source.query.count(),
        "Experiments": Experiment.query.count(),
        "Backtests": Backtest.query.count(),
        "Backtest Metrics": BacktestMetric.query.count(),
        "Journal Notes": ResearchNote.query.count(),
        "Resources": Resource.query.count(),
    }
    validation = _run_validation()
    return render_template(
        "settings/index.html",
        counts=counts,
        validation=validation,
        active_nav="settings",
    )


@settings_bp.route("/backup/db")
def download_db():
    db_path = os.path.join(os.path.dirname(current_app.root_path), "instance", "quantlab.db")
    if not os.path.exists(db_path):
        return Response("Database file not found.", status=404)
    return send_file(db_path, as_attachment=True, download_name="quantlab_backup.db")


@settings_bp.route("/export/strategies.csv")
def export_strategies_csv():
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["code", "name", "type", "status", "instruments", "timeframes", "archived", "summary", "hypothesis"])
    for s in Strategy.query.order_by(Strategy.code.asc()).all():
        writer.writerow([s.code, s.name, s.strategy_type, s.status, s.instruments, s.timeframes, s.is_archived, s.summary, s.hypothesis])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=quantlab_strategies.csv"},
    )


@settings_bp.route("/export/experiments.csv")
def export_experiments_csv():
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["code", "strategy_code", "title", "status", "is_baseline", "hypothesis", "changes_description", "conclusion"])
    for e in Experiment.query.order_by(Experiment.code.asc()).all():
        writer.writerow([e.code, e.strategy.code, e.title, e.status, e.is_baseline, e.hypothesis, e.changes_description, e.conclusion])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=quantlab_experiments.csv"},
    )


@settings_bp.route("/export/backtests.csv")
def export_backtests_csv():
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "strategy_code", "experiment_code", "instrument", "timeframe", "start_date", "end_date", "trade_count", "return_pct", "max_dd_pct", "win_rate_pct", "profit_factor", "sharpe_ratio"])
    for bt in Backtest.query.order_by(Backtest.id.asc()).all():
        writer.writerow([
            bt.id,
            bt.experiment.strategy.code,
            bt.experiment.code,
            bt.instrument,
            bt.timeframe,
            bt.start_date,
            bt.end_date,
            bt.trade_count,
            bt.metric_value("Return", ""),
            bt.metric_value("Max Drawdown", ""),
            bt.metric_value("Win Rate", ""),
            bt.metric_value("Profit Factor", ""),
            bt.metric_value("Sharpe Ratio", ""),
        ])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=quantlab_backtests.csv"},
    )
