from flask import Blueprint, render_template
from app.models.strategy import STRATEGY_STATUSES
from app.services.strategy_service import get_dashboard_stats

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    stats = get_dashboard_stats()
    return render_template(
        "dashboard.html",
        stats=stats,
        statuses=STRATEGY_STATUSES,
        active_nav="dashboard",
    )
