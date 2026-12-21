from flask import Blueprint, render_template, request
from app.models import Strategy, Backtest
from app.services.backtest_service import build_comparison_payload, search_backtests

analytics_bp = Blueprint("analytics", __name__, url_prefix="/analytics")


@analytics_bp.route("/")
def index():
    strategy_id = request.args.get("strategy_id", type=int)
    instrument = request.args.get("instrument", "").strip()
    selected_ids = request.args.getlist("ids", type=int)

    all_backtests = search_backtests(strategy_id=strategy_id, instrument=instrument)
    strategies = Strategy.query.filter_by(is_archived=False).order_by(Strategy.code.asc()).all()

    if selected_ids:
        compared = [bt for bt in all_backtests if bt.id in selected_ids]
    else:
        compared = all_backtests[:4]

    payload = build_comparison_payload(compared)
    return render_template(
        "analytics/index.html",
        all_backtests=all_backtests,
        compared=compared,
        selected_ids=[bt.id for bt in compared],
        strategies=strategies,
        filters={"strategy_id": strategy_id, "instrument": instrument},
        chart_payload=payload,
        active_nav="analytics",
    )
