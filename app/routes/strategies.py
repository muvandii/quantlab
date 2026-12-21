from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.models import db, Strategy, StrategyRule, Source, ResearchNote
from app.models.strategy import (
    STRATEGY_STATUSES,
    STRATEGY_TYPES,
    RULE_TYPES,
    SOURCE_TYPES,
)
from app.services.strategy_service import generate_strategy_code, search_strategies

strategies_bp = Blueprint("strategies", __name__, url_prefix="/strategies")


@strategies_bp.route("/")
def list_strategies():
    query = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    strategy_type = request.args.get("type", "").strip()
    sort = request.args.get("sort", "updated_desc").strip()
    show_archived = request.args.get("archived", "0") == "1"

    strategies = search_strategies(
        query=query,
        status=status,
        strategy_type=strategy_type,
        sort=sort,
        show_archived=show_archived,
    )
    return render_template(
        "strategies/list.html",
        strategies=strategies,
        statuses=STRATEGY_STATUSES,
        strategy_types=STRATEGY_TYPES,
        filters={
            "q": query,
            "status": status,
            "type": strategy_type,
            "sort": sort,
            "archived": show_archived,
        },
        active_nav="strategies",
    )


@strategies_bp.route("/new", methods=["GET", "POST"])
def create_strategy():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Strategy name is required.", "error")
            return render_template(
                "strategies/form.html",
                strategy=None,
                suggested_code=generate_strategy_code(),
                statuses=STRATEGY_STATUSES,
                strategy_types=STRATEGY_TYPES,
                rule_types=RULE_TYPES,
                source_types=SOURCE_TYPES,
                active_nav="new_strategy",
            )

        code = request.form.get("code", "").strip().upper() or generate_strategy_code()
        if Strategy.query.filter_by(code=code).first():
            flash(f"Strategy ID '{code}' already exists. Please choose a unique ID.", "error")
            return render_template(
                "strategies/form.html",
                strategy=None,
                suggested_code=generate_strategy_code(),
                statuses=STRATEGY_STATUSES,
                strategy_types=STRATEGY_TYPES,
                rule_types=RULE_TYPES,
                source_types=SOURCE_TYPES,
                active_nav="new_strategy",
            )

        status = request.form.get("status", "DISCOVERED")
        if status not in STRATEGY_STATUSES:
            status = "DISCOVERED"

        strategy = Strategy(
            code=code,
            name=name,
            strategy_type=request.form.get("strategy_type", "Trend Following"),
            status=status,
            instruments=request.form.get("instruments", "").strip(),
            timeframes=request.form.get("timeframes", "").strip(),
            summary=request.form.get("summary", "").strip(),
            hypothesis=request.form.get("hypothesis", "").strip(),
        )
        db.session.add(strategy)
        db.session.flush()

        # Optional initial source
        source_title = request.form.get("source_title", "").strip()
        if source_title:
            db.session.add(
                Source(
                    strategy_id=strategy.id,
                    title=source_title,
                    source_type=request.form.get("source_type", "Article"),
                    author=request.form.get("source_author", "").strip(),
                    url=request.form.get("source_url", "").strip(),
                    notes=request.form.get("source_notes", "").strip(),
                )
            )

        # Optional initial trading rules
        rule_types = request.form.getlist("rule_type[]")
        rule_titles = request.form.getlist("rule_title[]")
        rule_descs = request.form.getlist("rule_description[]")
        for r_type, r_title, r_desc in zip(rule_types, rule_titles, rule_descs):
            desc = (r_desc or "").strip()
            if desc:
                db.session.add(
                    StrategyRule(
                        strategy_id=strategy.id,
                        rule_type=r_type if r_type in RULE_TYPES else "ENTRY",
                        title=(r_title or "").strip(),
                        description=desc,
                    )
                )

        db.session.commit()
        flash(f"Strategy {strategy.code} created successfully.", "success")
        return redirect(url_for("strategies.detail_strategy", strategy_id=strategy.id))

    return render_template(
        "strategies/form.html",
        strategy=None,
        suggested_code=generate_strategy_code(),
        statuses=STRATEGY_STATUSES,
        strategy_types=STRATEGY_TYPES,
        rule_types=RULE_TYPES,
        source_types=SOURCE_TYPES,
        active_nav="new_strategy",
    )


@strategies_bp.route("/<int:strategy_id>")
def detail_strategy(strategy_id):
    strategy = db.get_or_404(Strategy, strategy_id)
    return render_template(
        "strategies/detail.html",
        strategy=strategy,
        statuses=STRATEGY_STATUSES,
        rule_types=RULE_TYPES,
        source_types=SOURCE_TYPES,
        active_nav="strategies",
    )


@strategies_bp.route("/<int:strategy_id>/edit", methods=["GET", "POST"])
def edit_strategy(strategy_id):
    strategy = db.get_or_404(Strategy, strategy_id)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Strategy name is required.", "error")
        else:
            code = request.form.get("code", "").strip().upper() or strategy.code
            existing = Strategy.query.filter(
                Strategy.code == code, Strategy.id != strategy.id
            ).first()
            if existing:
                flash(f"Strategy ID '{code}' is already used by another strategy.", "error")
            else:
                strategy.code = code
                strategy.name = name
                strategy.strategy_type = request.form.get("strategy_type", strategy.strategy_type)
                status = request.form.get("status", strategy.status)
                if status in STRATEGY_STATUSES:
                    strategy.status = status
                strategy.instruments = request.form.get("instruments", "").strip()
                strategy.timeframes = request.form.get("timeframes", "").strip()
                strategy.summary = request.form.get("summary", "").strip()
                strategy.hypothesis = request.form.get("hypothesis", "").strip()
                db.session.commit()
                flash(f"Strategy {strategy.code} updated.", "success")
                return redirect(url_for("strategies.detail_strategy", strategy_id=strategy.id))

    return render_template(
        "strategies/form.html",
        strategy=strategy,
        suggested_code=strategy.code,
        statuses=STRATEGY_STATUSES,
        strategy_types=STRATEGY_TYPES,
        rule_types=RULE_TYPES,
        source_types=SOURCE_TYPES,
        active_nav="strategies",
    )


@strategies_bp.route("/<int:strategy_id>/archive", methods=["POST"])
def toggle_archive(strategy_id):
    strategy = db.get_or_404(Strategy, strategy_id)
    strategy.is_archived = not strategy.is_archived
    db.session.commit()
    action = "archived" if strategy.is_archived else "restored"
    flash(f"Strategy {strategy.code} has been {action}.", "success")
    return redirect(request.referrer or url_for("strategies.list_strategies"))


@strategies_bp.route("/<int:strategy_id>/rules", methods=["POST"])
def add_rule(strategy_id):
    strategy = db.get_or_404(Strategy, strategy_id)
    description = request.form.get("description", "").strip()
    if not description:
        flash("Rule description is required.", "error")
    else:
        rule_type = request.form.get("rule_type", "ENTRY")
        if rule_type not in RULE_TYPES:
            rule_type = "OTHER"
        db.session.add(
            StrategyRule(
                strategy_id=strategy.id,
                rule_type=rule_type,
                title=request.form.get("title", "").strip(),
                description=description,
            )
        )
        db.session.commit()
        flash("Trading rule added.", "success")
    return redirect(url_for("strategies.detail_strategy", strategy_id=strategy.id))


@strategies_bp.route("/<int:strategy_id>/rules/<int:rule_id>/delete", methods=["POST"])
def delete_rule(strategy_id, rule_id):
    rule = StrategyRule.query.filter_by(id=rule_id, strategy_id=strategy_id).first_or_404()
    db.session.delete(rule)
    db.session.commit()
    flash("Trading rule removed.", "success")
    return redirect(url_for("strategies.detail_strategy", strategy_id=strategy_id))


@strategies_bp.route("/<int:strategy_id>/sources", methods=["POST"])
def add_source(strategy_id):
    strategy = db.get_or_404(Strategy, strategy_id)
    title = request.form.get("title", "").strip()
    if not title:
        flash("Source title is required.", "error")
    else:
        db.session.add(
            Source(
                strategy_id=strategy.id,
                title=title,
                source_type=request.form.get("source_type", "Article"),
                author=request.form.get("author", "").strip(),
                url=request.form.get("url", "").strip(),
                notes=request.form.get("notes", "").strip(),
            )
        )
        db.session.commit()
        flash("Source added.", "success")
    return redirect(url_for("strategies.detail_strategy", strategy_id=strategy.id))


@strategies_bp.route("/<int:strategy_id>/notes", methods=["POST"])
def add_note(strategy_id):
    strategy = db.get_or_404(Strategy, strategy_id)
    content = request.form.get("content", "").strip()
    if not content:
        flash("Note content is required.", "error")
    else:
        db.session.add(
            ResearchNote(
                strategy_id=strategy.id,
                title=request.form.get("title", "").strip() or "Observation",
                note_type=request.form.get("note_type", "Observation"),
                content=content,
            )
        )
        db.session.commit()
        flash("Research note added.", "success")
    return redirect(url_for("strategies.detail_strategy", strategy_id=strategy.id))
