import json
from datetime import datetime
from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.models import db, Strategy, Experiment, Backtest, BacktestMetric
from app.services.backtest_service import parse_backtesting_py_stats, search_backtests

backtests_bp = Blueprint("backtests", __name__, url_prefix="/backtests")


def _parse_date(val: str):
    val = (val or "").strip()
    if not val:
        return None
    try:
        return datetime.strptime(val, "%Y-%m-%d").date()
    except ValueError:
        return None


def _parse_float(val: str, default=None):
    val = (val or "").strip()
    if not val:
        return default
    try:
        return float(val)
    except ValueError:
        return default


def _parse_int(val: str, default=None):
    val = (val or "").strip()
    if not val:
        return default
    try:
        return int(float(val))
    except ValueError:
        return default


@backtests_bp.route("/")
def list_backtests():
    strategy_id = request.args.get("strategy_id", type=int)
    experiment_id = request.args.get("experiment_id", type=int)
    instrument = request.args.get("instrument", "").strip()

    backtests = search_backtests(
        strategy_id=strategy_id,
        experiment_id=experiment_id,
        instrument=instrument,
    )
    strategies = Strategy.query.filter_by(is_archived=False).order_by(Strategy.code.asc()).all()
    experiments = Experiment.query.filter_by(is_archived=False).order_by(Experiment.code.asc()).all()
    return render_template(
        "backtests/list.html",
        backtests=backtests,
        strategies=strategies,
        experiments=experiments,
        filters={
            "strategy_id": strategy_id,
            "experiment_id": experiment_id,
            "instrument": instrument,
        },
        active_nav="backtests",
    )


@backtests_bp.route("/new", methods=["GET", "POST"])
def create_backtest():
    experiments = (
        Experiment.query.filter_by(is_archived=False)
        .join(Strategy)
        .order_by(Strategy.code.asc(), Experiment.code.asc())
        .all()
    )
    preselected_experiment_id = request.args.get("experiment_id", type=int)

    if request.method == "POST":
        experiment_id = request.form.get("experiment_id", type=int)
        instrument = request.form.get("instrument", "").strip().upper()
        timeframe = request.form.get("timeframe", "").strip().upper()

        if not experiment_id or not db.session.get(Experiment, experiment_id):
            flash("Please select a valid experiment.", "error")
        elif not instrument or not timeframe:
            flash("Instrument and timeframe are required.", "error")
        else:
            raw_stats = request.form.get("backtesting_py_stats", "").strip()
            imported_metrics = []
            imported_trades = None
            if raw_stats:
                try:
                    imported_metrics, imported_trades = parse_backtesting_py_stats(raw_stats)
                except ValueError as exc:
                    flash(str(exc), "error")
                    return render_template(
                        "backtests/form.html",
                        experiments=experiments,
                        preselected_experiment_id=experiment_id,
                        active_nav="backtests",
                    )

            equity_curve_json = request.form.get("equity_curve_json", "").strip() or None
            if equity_curve_json:
                try:
                    parsed = json.loads(equity_curve_json)
                    if not isinstance(parsed, list):
                        raise ValueError("Equity curve JSON must be a list of {date, equity} objects.")
                except ValueError as exc:
                    flash(f"Invalid equity curve JSON: {exc}", "error")
                    return render_template(
                        "backtests/form.html",
                        experiments=experiments,
                        preselected_experiment_id=experiment_id,
                        active_nav="backtests",
                    )

            trades_json = request.form.get("trades_json", "").strip() or None
            if trades_json:
                try:
                    parsed_trades = json.loads(trades_json)
                    if not isinstance(parsed_trades, list):
                        raise ValueError("Trades JSON must be a list of trade objects.")
                except ValueError as exc:
                    flash(f"Invalid trades JSON: {exc}", "error")
                    return render_template(
                        "backtests/form.html",
                        experiments=experiments,
                        preselected_experiment_id=experiment_id,
                        active_nav="backtests",
                    )

            trade_count = _parse_int(request.form.get("trade_count", ""), default=imported_trades)
            bt = Backtest(
                experiment_id=experiment_id,
                instrument=instrument,
                timeframe=timeframe,
                start_date=_parse_date(request.form.get("start_date", "")),
                end_date=_parse_date(request.form.get("end_date", "")),
                initial_capital=_parse_float(request.form.get("initial_capital", ""), default=10000.0),
                trade_count=trade_count,
                equity_curve_json=equity_curve_json,
                trades_json=trades_json,
                notes=request.form.get("notes", "").strip(),
            )
            db.session.add(bt)
            db.session.flush()

            # Combine imported metrics and any manually entered metrics
            metric_dict = {(m["name"], m["unit"]): m["value"] for m in imported_metrics}
            manual_names = request.form.getlist("metric_name[]")
            manual_values = request.form.getlist("metric_value[]")
            manual_units = request.form.getlist("metric_unit[]")
            for m_name, m_val, m_unit in zip(manual_names, manual_values, manual_units):
                n = (m_name or "").strip()
                v = _parse_float(m_val)
                u = (m_unit or "").strip()
                if n and v is not None:
                    metric_dict[(n, u)] = v

            for (name, unit), value in metric_dict.items():
                db.session.add(
                    BacktestMetric(
                        backtest_id=bt.id,
                        name=name,
                        value=value,
                        unit=unit,
                    )
                )

            db.session.commit()
            flash(f"Backtest #{bt.id} ({bt.instrument} {bt.timeframe}) recorded.", "success")
            return redirect(url_for("backtests.detail_backtest", backtest_id=bt.id))

    return render_template(
        "backtests/form.html",
        experiments=experiments,
        preselected_experiment_id=preselected_experiment_id,
        active_nav="backtests",
    )


@backtests_bp.route("/<int:backtest_id>")
def detail_backtest(backtest_id):
    backtest = db.get_or_404(Backtest, backtest_id)
    equity_curve = backtest.equity_curve()
    drawdown_series = backtest.drawdown_series()
    trades = backtest.trades()
    return render_template(
        "backtests/detail.html",
        backtest=backtest,
        equity_curve=equity_curve,
        drawdown_series=drawdown_series,
        trades=trades,
        active_nav="backtests",
    )


@backtests_bp.route("/<int:backtest_id>/delete", methods=["POST"])
def delete_backtest(backtest_id):
    backtest = db.get_or_404(Backtest, backtest_id)
    db.session.delete(backtest)
    db.session.commit()
    flash(f"Backtest #{backtest_id} deleted.", "success")
    return redirect(url_for("backtests.list_backtests"))
