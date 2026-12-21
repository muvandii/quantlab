import re
from sqlalchemy import or_
from app.models import db, Experiment
from app.models.experiment import EXPERIMENT_STATUSES


def generate_experiment_code() -> str:
    """Return the next sequential experiment code such as EXP-001."""
    codes = db.session.query(Experiment.code).all()
    max_num = 0
    for (code,) in codes:
        match = re.search(r"(\d+)$", code or "")
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f"EXP-{max_num + 1:03d}"


def search_experiments(
    query: str = "",
    strategy_id: int | None = None,
    status: str = "",
    show_archived: bool = False,
):
    q = Experiment.query
    if not show_archived:
        q = q.filter(Experiment.is_archived.is_(False))

    if strategy_id:
        q = q.filter(Experiment.strategy_id == strategy_id)

    if status and status in EXPERIMENT_STATUSES:
        q = q.filter(Experiment.status == status)

    if query:
        like = f"%{query.strip()}%"
        q = q.filter(
            or_(
                Experiment.code.ilike(like),
                Experiment.title.ilike(like),
                Experiment.hypothesis.ilike(like),
                Experiment.changes_description.ilike(like),
                Experiment.conclusion.ilike(like),
            )
        )

    return q.order_by(Experiment.updated_at.desc()).all()


def compare_with_baseline(experiment: Experiment):
    """Compare an experiment's parameters against its strategy's baseline experiment."""
    baseline = (
        Experiment.query.filter_by(
            strategy_id=experiment.strategy_id,
            is_baseline=True,
            is_archived=False,
        )
        .filter(Experiment.id != experiment.id)
        .first()
    )
    if not baseline:
        return None, []

    base_params = baseline.params_map()
    exp_params = experiment.params_map()
    all_keys = sorted(set(base_params.keys()) | set(exp_params.keys()))

    diffs = []
    for key in all_keys:
        b_val = base_params.get(key)
        e_val = exp_params.get(key)
        if b_val is None:
            change = "added"
        elif e_val is None:
            change = "removed"
        elif b_val != e_val:
            change = "changed"
        else:
            change = "unchanged"
        diffs.append(
            {
                "name": key,
                "baseline_value": b_val if b_val is not None else "—",
                "experiment_value": e_val if e_val is not None else "—",
                "change": change,
            }
        )
    return baseline, diffs
