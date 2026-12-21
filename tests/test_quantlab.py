import pytest
from app import create_app
from app.models import db, Strategy, Experiment, ExperimentParameter
from config import TestConfig


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_dashboard_renders(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Research Dashboard" in res.data


def test_create_strategy_with_source_and_rules(client, app):
    res = client.post(
        "/strategies/new",
        data={
            "code": "STR-001",
            "name": "Donchian Breakout",
            "strategy_type": "Breakout",
            "status": "DOCUMENTED",
            "instruments": "EURUSD, XAUUSD",
            "timeframes": "H4, D1",
            "summary": "Channel breakout strategy.",
            "hypothesis": "20-bar breakouts exhibit drift.",
            "source_title": "Way of the Turtle",
            "source_type": "Book",
            "source_author": "Curtis Faith",
            "rule_type[]": ["ENTRY", "EXIT"],
            "rule_title[]": ["Long Entry", "Long Exit"],
            "rule_description[]": [
                "Buy when close > 20-bar high",
                "Sell when close < 10-bar low",
            ],
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Donchian Breakout" in res.data
    assert b"Way of the Turtle" in res.data
    assert b"Buy when close &gt; 20-bar high" in res.data

    with app.app_context():
        s = Strategy.query.filter_by(code="STR-001").first()
        assert s is not None
        assert len(s.rules) == 2
        assert len(s.sources) == 1


def test_search_filter_and_archive_strategy(client, app):
    with app.app_context():
        s1 = Strategy(code="STR-001", name="Alpha Trend", status="DISCOVERED", strategy_type="Trend Following")
        s2 = Strategy(code="STR-002", name="Beta Reversion", status="APPROVED", strategy_type="Mean Reversion")
        db.session.add_all([s1, s2])
        db.session.commit()
        s1_id = s1.id

    res = client.get("/strategies/?q=Alpha")
    assert b"Alpha Trend" in res.data
    assert b"Beta Reversion" not in res.data

    res = client.get("/strategies/?status=APPROVED")
    assert b"Beta Reversion" in res.data
    assert b"Alpha Trend" not in res.data

    client.post(f"/strategies/{s1_id}/archive", follow_redirects=True)
    res = client.get("/strategies/")
    assert b"Alpha Trend" not in res.data

    res_archived = client.get("/strategies/?archived=1")
    assert b"Alpha Trend" in res_archived.data


def test_experiment_baseline_comparison(client, app):
    with app.app_context():
        s = Strategy(code="STR-001", name="Donchian Breakout")
        db.session.add(s)
        db.session.flush()

        base = Experiment(code="EXP-001", strategy_id=s.id, title="Baseline", is_baseline=True, status="COMPLETED")
        db.session.add(base)
        db.session.flush()
        db.session.add(ExperimentParameter(experiment_id=base.id, name="entry_window", value="20"))
        db.session.add(ExperimentParameter(experiment_id=base.id, name="exit_window", value="10"))
        db.session.commit()
        strategy_id = s.id

    res = client.post(
        "/experiments/new",
        data={
            "code": "EXP-002",
            "strategy_id": str(strategy_id),
            "title": "Longer Exit + EMA Filter",
            "hypothesis": "Fewer whipsaws",
            "status": "PLANNED",
            "param_name[]": ["entry_window", "exit_window", "trend_ema"],
            "param_value[]": ["20", "15", "200"],
            "param_desc[]": ["", "widened", "new filter"],
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Comparison vs Baseline" in res.data
    assert b"unchanged" in res.data
    assert b"changed" in res.data
    assert b"added" in res.data


def test_backtest_import_and_analytics(client, app):
    with app.app_context():
        s = Strategy(code="STR-001", name="Donchian Breakout")
        db.session.add(s)
        db.session.flush()
        exp = Experiment(code="EXP-001", strategy_id=s.id, title="Baseline", is_baseline=True)
        db.session.add(exp)
        db.session.commit()
        exp_id = exp.id

    res = client.post(
        "/backtests/new",
        data={
            "experiment_id": str(exp_id),
            "instrument": "EURUSD",
            "timeframe": "D1",
            "start_date": "2024-01-01",
            "end_date": "2024-12-31",
            "initial_capital": "10000",
            "backtesting_py_stats": '{"Return [%]": 25.0, "Max. Drawdown [%]": -4.2, "Sharpe Ratio": 1.35, "Win Rate [%]": 52.0, "Profit Factor": 1.8, "# Trades": 30}',
            "equity_curve_json": '[{"date": "2024-01-01", "equity": 10000}, {"date": "2024-06-01", "equity": 11200}, {"date": "2024-12-31", "equity": 12500}]',
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"EURUSD D1" in res.data
    assert b"25.0%" in res.data
    assert b"equity-chart" in res.data

    res_analytics = client.get("/analytics/")
    assert res_analytics.status_code == 200
    assert b"Side-by-Side Metrics" in res_analytics.data
    assert b"compare-equity-chart" in res_analytics.data


def test_phase3_journal_resources_and_settings(client):
    # Journal entry
    res = client.post(
        "/journal/new",
        data={
            "title": "Volatility Regime Note",
            "note_type": "Lesson Learned",
            "content": "Breakout strategies degrade in low-volatility chop.",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Volatility Regime Note" in res.data

    # Resource library entry
    res = client.post(
        "/resources/new",
        data={
            "title": "ATR Position Sizer",
            "resource_type": "Risk Management",
            "tags": "atr, risk",
            "code_snippet": "def size(eq, risk, atr): return eq * risk / atr",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"ATR Position Sizer" in res.data

    # Settings & CSV export
    res = client.get("/settings/")
    assert res.status_code == 200
    assert b"Data Validation Check" in res.data

    res_csv = client.get("/settings/export/strategies.csv")
    assert res_csv.status_code == 200
    assert res_csv.mimetype == "text/csv"


