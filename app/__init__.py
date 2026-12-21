import os
import json
from datetime import date
import click
from flask import Flask
from config import Config
from app.models import (
    db,
    Strategy,
    StrategyRule,
    Source,
    Experiment,
    ExperimentParameter,
    Backtest,
    BacktestMetric,
    ResearchNote,
)


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure instance directory exists for SQLite database
    instance_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "instance")
    os.makedirs(instance_dir, exist_ok=True)

    db.init_app(app)

    from app.routes.dashboard import dashboard_bp
    from app.routes.strategies import strategies_bp
    from app.routes.experiments import experiments_bp
    from app.routes.backtests import backtests_bp
    from app.routes.analytics import analytics_bp
    from app.routes.journal import journal_bp
    from app.routes.resources import resources_bp
    from app.routes.settings import settings_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(strategies_bp)
    app.register_blueprint(experiments_bp)
    app.register_blueprint(backtests_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(journal_bp)
    app.register_blueprint(resources_bp)
    app.register_blueprint(settings_bp)

    @app.context_processor
    def inject_globals():
        return {"app_version": app.config.get("APP_VERSION", "0.1.0")}

    with app.app_context():
        db.create_all()

    register_cli(app)
    return app


def register_cli(app: Flask):
    @app.cli.command("seed")
    def seed_command():
        """Seed the database with sample strategies and experiments for exploration."""
        if Strategy.query.first():
            click.echo("Database already contains strategies. Skipping seed.")
            return

        s1 = Strategy(
            code="STR-001",
            name="Donchian Breakout",
            strategy_type="Breakout",
            status="DOCUMENTED",
            instruments="EURUSD, XAUUSD, BTCUSD",
            timeframes="H4, D1",
            summary="Classic Turtle-inspired channel breakout capturing sustained directional moves.",
            hypothesis="Markets that break above their 20-period high exhibit positive short-to-medium term drift.",
        )
        db.session.add(s1)
        db.session.flush()
        db.session.add_all(
            [
                StrategyRule(
                    strategy_id=s1.id,
                    rule_type="ENTRY",
                    title="Long Breakout",
                    description="Enter long when close breaks above the highest high of the last 20 bars.",
                ),
                StrategyRule(
                    strategy_id=s1.id,
                    rule_type="EXIT",
                    title="Trailing Channel Exit",
                    description="Exit long when close drops below the lowest low of the last 10 bars.",
                ),
                StrategyRule(
                    strategy_id=s1.id,
                    rule_type="RISK",
                    title="ATR Stop & Position Sizing",
                    description="Risk 1% of account equity per trade using a 2x ATR(14) initial stop loss.",
                ),
                Source(
                    strategy_id=s1.id,
                    title="Way of the Turtle",
                    source_type="Book",
                    author="Curtis Faith",
                    notes="Original breakout rules adapted for spot FX and metals.",
                ),
                ResearchNote(
                    strategy_id=s1.id,
                    title="Range-bound sensitivity",
                    note_type="Observation",
                    content="Expect whipsaws during prolonged Asian session consolidation; test an ADX trend filter.",
                ),
            ]
        )

        e1 = Experiment(
            code="EXP-001",
            strategy_id=s1.id,
            title="Baseline 20/10 Donchian Channel",
            hypothesis="Establish reference performance using classic 20-bar entry and 10-bar exit.",
            changes_description="Initial unmodified parameters from literature.",
            status="COMPLETED",
            is_baseline=True,
            conclusion="Ready for backtesting.py run against EURUSD and XAUUSD D1 data.",
        )
        db.session.add(e1)
        db.session.flush()
        db.session.add_all(
            [
                ExperimentParameter(experiment_id=e1.id, name="entry_window", value="20", description="High/low breakout lookback"),
                ExperimentParameter(experiment_id=e1.id, name="exit_window", value="10", description="Trailing channel exit lookback"),
                ExperimentParameter(experiment_id=e1.id, name="atr_period", value="14", description="Volatility period"),
                ExperimentParameter(experiment_id=e1.id, name="atr_stop_mult", value="2.0", description="Stop loss ATR multiplier"),
            ]
        )

        e2 = Experiment(
            code="EXP-002",
            strategy_id=s1.id,
            title="Add 200 EMA Trend Filter",
            hypothesis="Filtering counter-trend breakouts with a 200 EMA should reduce false signals.",
            changes_description="Long only when price > EMA(200); increased exit_window to 15.",
            status="PLANNED",
            is_baseline=False,
        )
        db.session.add(e2)
        db.session.flush()
        db.session.add_all(
            [
                ExperimentParameter(experiment_id=e2.id, name="entry_window", value="20"),
                ExperimentParameter(experiment_id=e2.id, name="exit_window", value="15"),
                ExperimentParameter(experiment_id=e2.id, name="atr_period", value="14"),
                ExperimentParameter(experiment_id=e2.id, name="atr_stop_mult", value="2.0"),
                ExperimentParameter(experiment_id=e2.id, name="trend_ema", value="200", description="Directional filter"),
            ]
        )

        s2 = Strategy(
            code="STR-002",
            name="RSI(2) Mean Reversion",
            strategy_type="Mean Reversion",
            status="DISCOVERED",
            instruments="SPY, QQQ, US500",
            timeframes="D1",
            summary="Short-term pullback strategy buying deeply oversold index ETFs in primary uptrends.",
            hypothesis="Equity indices exhibit short-term mean reversion after extreme 2-period RSI readings above the 200 SMA.",
        )
        db.session.add(s2)
        db.session.flush()
        db.session.add_all(
            [
                StrategyRule(
                    strategy_id=s2.id,
                    rule_type="FILTER",
                    title="Primary Uptrend",
                    description="Only take long entries when close is above the 200-day simple moving average.",
                ),
                StrategyRule(
                    strategy_id=s2.id,
                    rule_type="ENTRY",
                    title="Oversold Pullback",
                    description="Enter long at the close when RSI(2) closes below 10.",
                ),
                StrategyRule(
                    strategy_id=s2.id,
                    rule_type="EXIT",
                    title="Short-Term Snapback",
                    description="Exit when close finishes above the 5-day simple moving average.",
                ),
                Source(
                    strategy_id=s2.id,
                    title="Short Term Trading Strategies That Work",
                    source_type="Book",
                    author="Larry Connors & Cesar Alvarez",
                ),
            ]
        )

        # Sample Backtests for Phase 2 (M4-M5)
        bt1 = Backtest(
            experiment_id=e1.id,
            instrument="EURUSD",
            timeframe="D1",
            start_date=date(2023, 1, 1),
            end_date=date(2024, 12, 31),
            initial_capital=10000.0,
            trade_count=48,
            equity_curve_json=json.dumps([
                {"date": "2023-01-01", "equity": 10000},
                {"date": "2023-03-01", "equity": 10420},
                {"date": "2023-05-01", "equity": 10110},
                {"date": "2023-07-01", "equity": 10890},
                {"date": "2023-09-01", "equity": 11340},
                {"date": "2023-11-01", "equity": 10980},
                {"date": "2024-01-01", "equity": 11650},
                {"date": "2024-04-01", "equity": 12210},
                {"date": "2024-07-01", "equity": 11920},
                {"date": "2024-10-01", "equity": 12680},
                {"date": "2024-12-31", "equity": 12940},
            ]),
            trades_json=json.dumps([
                {"entry_date": "2023-01-12", "exit_date": "2023-02-09", "side": "LONG", "return_pct": 2.45, "pnl": 245.0},
                {"entry_date": "2023-03-05", "exit_date": "2023-03-22", "side": "LONG", "return_pct": -1.12, "pnl": -116.7},
                {"entry_date": "2023-06-14", "exit_date": "2023-07-28", "side": "LONG", "return_pct": 4.10, "pnl": 414.5},
            ]),
            notes="Baseline 20/10 Donchian breakout on EURUSD D1.",
        )
        db.session.add(bt1)
        db.session.flush()
        db.session.add_all([
            BacktestMetric(backtest_id=bt1.id, name="Return", value=29.4, unit="%"),
            BacktestMetric(backtest_id=bt1.id, name="Max Drawdown", value=-3.17, unit="%"),
            BacktestMetric(backtest_id=bt1.id, name="Win Rate", value=45.8, unit="%"),
            BacktestMetric(backtest_id=bt1.id, name="Profit Factor", value=1.62, unit=""),
            BacktestMetric(backtest_id=bt1.id, name="Sharpe Ratio", value=1.18, unit=""),
            BacktestMetric(backtest_id=bt1.id, name="Expectancy", value=0.61, unit="%"),
        ])

        bt2 = Backtest(
            experiment_id=e2.id,
            instrument="EURUSD",
            timeframe="D1",
            start_date=date(2023, 1, 1),
            end_date=date(2024, 12, 31),
            initial_capital=10000.0,
            trade_count=34,
            equity_curve_json=json.dumps([
                {"date": "2023-01-01", "equity": 10000},
                {"date": "2023-03-01", "equity": 10310},
                {"date": "2023-05-01", "equity": 10240},
                {"date": "2023-07-01", "equity": 10980},
                {"date": "2023-09-01", "equity": 11520},
                {"date": "2023-11-01", "equity": 11410},
                {"date": "2024-01-01", "equity": 12050},
                {"date": "2024-04-01", "equity": 12690},
                {"date": "2024-07-01", "equity": 12540},
                {"date": "2024-10-01", "equity": 13320},
                {"date": "2024-12-31", "equity": 13780},
            ]),
            trades_json=json.dumps([
                {"entry_date": "2023-01-18", "exit_date": "2023-02-14", "side": "LONG", "return_pct": 2.90, "pnl": 290.0},
                {"entry_date": "2023-06-14", "exit_date": "2023-08-02", "side": "LONG", "return_pct": 5.20, "pnl": 532.4},
            ]),
            notes="200 EMA filter reduced counter-trend whipsaws and lowered drawdown.",
        )
        db.session.add(bt2)
        db.session.flush()
        db.session.add_all([
            BacktestMetric(backtest_id=bt2.id, name="Return", value=37.8, unit="%"),
            BacktestMetric(backtest_id=bt2.id, name="Max Drawdown", value=-1.18, unit="%"),
            BacktestMetric(backtest_id=bt2.id, name="Win Rate", value=52.9, unit="%"),
            BacktestMetric(backtest_id=bt2.id, name="Profit Factor", value=2.04, unit=""),
            BacktestMetric(backtest_id=bt2.id, name="Sharpe Ratio", value=1.54, unit=""),
            BacktestMetric(backtest_id=bt2.id, name="Expectancy", value=1.11, unit="%"),
        ])

        db.session.commit()
        click.echo("Seeded QuantLab with sample strategies, experiments, and backtests.")
