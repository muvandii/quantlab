from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import or_
from app.models import db, Strategy, Experiment, ResearchNote
from app.models.research import NOTE_TYPES

journal_bp = Blueprint("journal", __name__, url_prefix="/journal")


@journal_bp.route("/")
def index():
    q_text = request.args.get("q", "").strip()
    note_type = request.args.get("type", "").strip()
    strategy_id = request.args.get("strategy_id", type=int)

    q = ResearchNote.query
    if note_type and note_type in NOTE_TYPES:
        q = q.filter(ResearchNote.note_type == note_type)
    if strategy_id:
        q = q.filter(ResearchNote.strategy_id == strategy_id)
    if q_text:
        like = f"%{q_text}%"
        q = q.filter(or_(ResearchNote.title.ilike(like), ResearchNote.content.ilike(like)))

    notes = q.order_by(ResearchNote.created_at.desc()).all()
    strategies = Strategy.query.filter_by(is_archived=False).order_by(Strategy.code.asc()).all()
    experiments = Experiment.query.filter_by(is_archived=False).order_by(Experiment.code.asc()).all()
    return render_template(
        "journal/index.html",
        notes=notes,
        strategies=strategies,
        experiments=experiments,
        note_types=NOTE_TYPES,
        filters={"q": q_text, "type": note_type, "strategy_id": strategy_id},
        active_nav="journal",
    )


@journal_bp.route("/new", methods=["POST"])
def create_note():
    title = request.form.get("title", "").strip() or "Research Note"
    content = request.form.get("content", "").strip()
    if not content:
        flash("Note content is required.", "error")
        return redirect(url_for("journal.index"))

    note_type = request.form.get("note_type", "General")
    if note_type not in NOTE_TYPES:
        note_type = "General"

    strategy_id = request.form.get("strategy_id", type=int) or None
    experiment_id = request.form.get("experiment_id", type=int) or None

    db.session.add(
        ResearchNote(
            title=title,
            note_type=note_type,
            content=content,
            strategy_id=strategy_id,
            experiment_id=experiment_id,
        )
    )
    db.session.commit()
    flash("Journal entry saved.", "success")
    return redirect(url_for("journal.index"))


@journal_bp.route("/<int:note_id>/delete", methods=["POST"])
def delete_note(note_id):
    note = db.get_or_404(ResearchNote, note_id)
    db.session.delete(note)
    db.session.commit()
    flash("Journal entry deleted.", "success")
    return redirect(url_for("journal.index"))
