from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import or_
from app.models import db, Resource
from app.models.research import RESOURCE_TYPES

resources_bp = Blueprint("resources", __name__, url_prefix="/resources")


@resources_bp.route("/")
def index():
    q_text = request.args.get("q", "").strip()
    resource_type = request.args.get("type", "").strip()

    q = Resource.query
    if resource_type and resource_type in RESOURCE_TYPES:
        q = q.filter(Resource.resource_type == resource_type)
    if q_text:
        like = f"%{q_text}%"
        q = q.filter(
            or_(
                Resource.title.ilike(like),
                Resource.tags.ilike(like),
                Resource.notes.ilike(like),
                Resource.code_snippet.ilike(like),
            )
        )

    resources = q.order_by(Resource.created_at.desc()).all()
    return render_template(
        "resources/index.html",
        resources=resources,
        resource_types=RESOURCE_TYPES,
        filters={"q": q_text, "type": resource_type},
        active_nav="resources",
    )


@resources_bp.route("/new", methods=["POST"])
def create_resource():
    title = request.form.get("title", "").strip()
    if not title:
        flash("Resource title is required.", "error")
        return redirect(url_for("resources.index"))

    r_type = request.form.get("resource_type", "Python Snippet")
    if r_type not in RESOURCE_TYPES:
        r_type = "Other"

    db.session.add(
        Resource(
            title=title,
            resource_type=r_type,
            url=request.form.get("url", "").strip(),
            tags=request.form.get("tags", "").strip(),
            code_snippet=request.form.get("code_snippet", "").strip(),
            notes=request.form.get("notes", "").strip(),
        )
    )
    db.session.commit()
    flash("Resource saved to library.", "success")
    return redirect(url_for("resources.index"))


@resources_bp.route("/<int:resource_id>/delete", methods=["POST"])
def delete_resource(resource_id):
    resource = db.get_or_404(Resource, resource_id)
    db.session.delete(resource)
    db.session.commit()
    flash("Resource removed.", "success")
    return redirect(url_for("resources.index"))
