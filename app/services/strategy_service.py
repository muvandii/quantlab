import re
from sqlalchemy import or_
from app.models import db, Strategy, Experiment, Backtest
from app.models.strategy import STRATEGY_STATUSES


def generate_strategy_code() -> str:
    """Return the next sequential strategy code such as STR-001."""
    codes = db.session.query(Strategy.code).all()
    max_num = 0
    for (code,) in codes:
        match = re.search(r"(\d+)$", code or "")
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f"STR-{max_num + 1:03d}"


def search_strategies(
    query: str = "",
    status: str = "",
    strategy_type: str = "",
    sort: str = "updated_desc",
    show_archived: bool = False,
):
    q = Strategy.query
    if not show_archived:
        q = q.filter(Strategy.is_archived.is_(False))

    if query:
        like = f"%{query.strip()}%"
        q = q.filter(
            or_(
                Strategy.code.ilike(like),
                Strategy.name.ilike(like),
                Strategy.instruments.ilike(like),
                Strategy.timeframes.ilike(like),
                Strategy.summary.ilike(like),
                Strategy.hypothesis.ilike(like),
            )
        )

    if status and status in STRATEGY_STATUSES:
        q = q.filter(Strategy.status == status)

    if strategy_type:
        q = q.filter(Strategy.strategy_type == strategy_type)

    sort_map = {
        "updated_desc": Strategy.updated_at.desc(),
        "created_desc": Strategy.created_at.desc(),
        "code_asc": Strategy.code.asc(),
        "code_desc": Strategy.code.desc(),
        "name_asc": Strategy.name.asc(),
        "status_asc": Strategy.status.asc(),
    }
    q = q.order_by(sort_map.get(sort, Strategy.updated_at.desc()))
    return q.all()


def get_dashboard_stats():
    active_strategies = Strategy.query.filter_by(is_archived=False)
    total_strategies = active_strategies.count()
    archived_strategies = Strategy.query.filter_by(is_archived=True).count()
    total_experiments = Experiment.query.filter_by(is_archived=False).count()
    total_backtests = Backtest.query.count()

    status_counts = {s: 0 for s in STRATEGY_STATUSES}
    for row in (
        db.session.query(Strategy.status, db.func.count(Strategy.id))
        .filter(Strategy.is_archived.is_(False))
        .group_by(Strategy.status)
        .all()
    ):
        status_counts[row[0]] = row[1]

    recent_strategies = (
        Strategy.query.filter_by(is_archived=False)
        .order_by(Strategy.updated_at.desc())
        .limit(6)
        .all()
    )
    recent_experiments = (
        Experiment.query.filter_by(is_archived=False)
        .order_by(Experiment.updated_at.desc())
        .limit(6)
        .all()
    )

    return {
        "total_strategies": total_strategies,
        "archived_strategies": archived_strategies,
        "total_experiments": total_experiments,
        "total_backtests": total_backtests,
        "status_counts": status_counts,
        "recent_strategies": recent_strategies,
        "recent_experiments": recent_experiments,
    }
