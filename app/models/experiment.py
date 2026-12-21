from datetime import datetime, timezone
from app.models import db

EXPERIMENT_STATUSES = [
    "PLANNED",
    "RUNNING",
    "COMPLETED",
    "INCONCLUSIVE",
    "REJECTED",
    "PROMOTED",
]


def _utcnow():
    return datetime.now(timezone.utc)


class Experiment(db.Model):
    __tablename__ = "experiments"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), unique=True, nullable=False, index=True)  # e.g. EXP-001
    strategy_id = db.Column(db.Integer, db.ForeignKey("strategies.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    hypothesis = db.Column(db.Text, default="")
    changes_description = db.Column(db.Text, default="")
    status = db.Column(db.String(32), nullable=False, default="PLANNED", index=True)
    is_baseline = db.Column(db.Boolean, nullable=False, default=False)
    conclusion = db.Column(db.Text, default="")
    is_archived = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    strategy = db.relationship("Strategy", back_populates="experiments")
    parameters = db.relationship(
        "ExperimentParameter",
        back_populates="experiment",
        cascade="all, delete-orphan",
        order_by="ExperimentParameter.name",
    )
    backtests = db.relationship(
        "Backtest",
        back_populates="experiment",
        cascade="all, delete-orphan",
        order_by="Backtest.created_at.desc()",
    )

    def params_map(self):
        return {p.name: p.value for p in self.parameters}

    def __repr__(self):
        return f"<Experiment {self.code}: {self.title}>"


class ExperimentParameter(db.Model):
    __tablename__ = "experiment_parameters"

    id = db.Column(db.Integer, primary_key=True)
    experiment_id = db.Column(db.Integer, db.ForeignKey("experiments.id"), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    value = db.Column(db.String(160), nullable=False)
    description = db.Column(db.String(255), default="")

    experiment = db.relationship("Experiment", back_populates="parameters")

    def __repr__(self):
        return f"<ExperimentParameter {self.name}={self.value}>"
