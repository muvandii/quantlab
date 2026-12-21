from datetime import datetime, timezone
from app.models import db

STRATEGY_STATUSES = [
    "DISCOVERED",
    "DOCUMENTED",
    "IMPLEMENTED",
    "BACKTESTED",
    "APPROVED",
    "REJECTED",
]

STRATEGY_TYPES = [
    "Trend Following",
    "Mean Reversion",
    "Breakout",
    "Momentum",
    "Statistical Arbitrage",
    "Volatility",
    "Event Driven",
    "Price Action",
    "Other",
]

RULE_TYPES = ["ENTRY", "EXIT", "RISK", "FILTER", "POSITION_SIZING", "OTHER"]

SOURCE_TYPES = ["Paper", "Book", "Article", "YouTube", "GitHub", "Blog", "Personal", "Other"]


def _utcnow():
    return datetime.now(timezone.utc)


class Strategy(db.Model):
    __tablename__ = "strategies"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False, index=True)  # e.g. STR-001
    name = db.Column(db.String(160), nullable=False)
    strategy_type = db.Column(db.String(64), nullable=False, default="Trend Following")
    status = db.Column(db.String(32), nullable=False, default="DISCOVERED", index=True)
    instruments = db.Column(db.String(255), default="")  # e.g. EURUSD, XAUUSD, SPY
    timeframes = db.Column(db.String(120), default="")   # e.g. H1, H4, D1
    summary = db.Column(db.Text, default="")
    hypothesis = db.Column(db.Text, default="")
    is_archived = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    rules = db.relationship(
        "StrategyRule",
        back_populates="strategy",
        cascade="all, delete-orphan",
        order_by="StrategyRule.id",
    )
    sources = db.relationship(
        "Source",
        back_populates="strategy",
        cascade="all, delete-orphan",
        order_by="Source.id",
    )
    experiments = db.relationship(
        "Experiment",
        back_populates="strategy",
        cascade="all, delete-orphan",
        order_by="Experiment.created_at.desc()",
    )
    notes = db.relationship(
        "ResearchNote",
        back_populates="strategy",
        cascade="all, delete-orphan",
        order_by="ResearchNote.created_at.desc()",
    )
    attachments = db.relationship(
        "Attachment",
        back_populates="strategy",
        cascade="all, delete-orphan",
        order_by="Attachment.created_at.desc()",
    )

    def __repr__(self):
        return f"<Strategy {self.code}: {self.name}>"


class StrategyRule(db.Model):
    __tablename__ = "strategy_rules"

    id = db.Column(db.Integer, primary_key=True)
    strategy_id = db.Column(db.Integer, db.ForeignKey("strategies.id"), nullable=False, index=True)
    rule_type = db.Column(db.String(32), nullable=False, default="ENTRY")
    title = db.Column(db.String(160), nullable=False, default="")
    description = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    strategy = db.relationship("Strategy", back_populates="rules")

    def __repr__(self):
        return f"<StrategyRule {self.rule_type}: {self.title or self.description[:24]}>"


class Source(db.Model):
    __tablename__ = "sources"

    id = db.Column(db.Integer, primary_key=True)
    strategy_id = db.Column(db.Integer, db.ForeignKey("strategies.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    source_type = db.Column(db.String(40), nullable=False, default="Article")
    author = db.Column(db.String(120), default="")
    url = db.Column(db.String(500), default="")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    strategy = db.relationship("Strategy", back_populates="sources")

    def __repr__(self):
        return f"<Source {self.source_type}: {self.title}>"
