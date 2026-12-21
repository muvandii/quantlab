from datetime import datetime, timezone
from app.models import db

NOTE_TYPES = ["General", "Observation", "Lesson Learned", "Research Question"]

RESOURCE_TYPES = [
    "Indicator Library",
    "Risk Management",
    "Python Snippet",
    "SSRN Paper",
    "Book / Article",
    "YouTube Tutorial",
    "GitHub Repo",
    "Other",
]


def _utcnow():
    return datetime.now(timezone.utc)


class ResearchNote(db.Model):
    __tablename__ = "research_notes"

    id = db.Column(db.Integer, primary_key=True)
    strategy_id = db.Column(db.Integer, db.ForeignKey("strategies.id"), nullable=True, index=True)
    experiment_id = db.Column(db.Integer, db.ForeignKey("experiments.id"), nullable=True, index=True)
    title = db.Column(db.String(160), nullable=False, default="Observation")
    note_type = db.Column(db.String(40), nullable=False, default="Observation")
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    strategy = db.relationship("Strategy", back_populates="notes")
    experiment = db.relationship("Experiment")

    def __repr__(self):
        return f"<ResearchNote {self.title}>"


class Resource(db.Model):
    """Reusable research resources: code snippets, indicators, papers, repos."""

    __tablename__ = "resources"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    resource_type = db.Column(db.String(50), nullable=False, default="Python Snippet", index=True)
    url = db.Column(db.String(500), default="")
    tags = db.Column(db.String(255), default="")
    code_snippet = db.Column(db.Text, default="")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    def __repr__(self):
        return f"<Resource {self.resource_type}: {self.title}>"


class Attachment(db.Model):
    __tablename__ = "attachments"

    id = db.Column(db.Integer, primary_key=True)
    strategy_id = db.Column(db.Integer, db.ForeignKey("strategies.id"), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    description = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    strategy = db.relationship("Strategy", back_populates="attachments")

    def __repr__(self):
        return f"<Attachment {self.filename}>"
