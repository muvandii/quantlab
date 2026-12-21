from flask import Blueprint, flash, redirect, render_template, request, url_for
from app.models import db, Strategy, Experiment, ExperimentParameter
from app.models.experiment import EXPERIMENT_STATUSES
from app.services.experiment_service import (
    compare_with_baseline,
    generate_experiment_code,
    search_experiments,
)

experiments_bp = Blueprint("experiments", __name__, url_prefix="/experiments")


@experiments_bp.route("/")
def list_experiments():
    query = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    strategy_id = request.args.get("strategy_id", type=int)
    show_archived = request.args.get("archived", "0") == "1"

    experiments = search_experiments(
        query=query,
        strategy_id=strategy_id,
        status=status,
        show_archived=show_archived,
    )
    strategies = Strategy.query.filter_by(is_archived=False).order_by(Strategy.code.asc()).all()
    return render_template(
        "experiments/list.html",
        experiments=experiments,
        strategies=strategies,
        statuses=EXPERIMENT_STATUSES,
        filters={
            "q": query,
            "status": status,
            "strategy_id": strategy_id,
            "archived": show_archived,
        },
        active_nav="experiments",
    )


@experiments_bp.route("/new", methods=["GET", "POST"])
def create_experiment():
    strategies = Strategy.query.filter_by(is_archived=False).order_by(Strategy.code.asc()).all()
    preselected_strategy_id = request.args.get("strategy_id", type=int)

    if request.method == "POST":
        strategy_id = request.form.get("strategy_id", type=int)
        title = request.form.get("title", "").strip()

        if not strategy_id or not db.session.get(Strategy, strategy_id):
            flash("Please select a valid strategy.", "error")
        elif not title:
            flash("Experiment title is required.", "error")
        else:
            code = request.form.get("code", "").strip().upper() or generate_experiment_code()
            if Experiment.query.filter_by(code=code).first():
                flash(f"Experiment ID '{code}' already exists.", "error")
            else:
                status = request.form.get("status", "PLANNED")
                if status not in EXPERIMENT_STATUSES:
                    status = "PLANNED"
                is_baseline = request.form.get("is_baseline") == "on"

                experiment = Experiment(
                    code=code,
                    strategy_id=strategy_id,
                    title=title,
                    hypothesis=request.form.get("hypothesis", "").strip(),
                    changes_description=request.form.get("changes_description", "").strip(),
                    status=status,
                    is_baseline=is_baseline,
                    conclusion=request.form.get("conclusion", "").strip(),
                )
                db.session.add(experiment)
                db.session.flush()

                names = request.form.getlist("param_name[]")
                values = request.form.getlist("param_value[]")
                descs = request.form.getlist("param_desc[]")
                for p_name, p_val, p_desc in zip(names, values, descs):
                    n = (p_name or "").strip()
                    v = (p_val or "").strip()
                    if n and v:
                        db.session.add(
                            ExperimentParameter(
                                experiment_id=experiment.id,
                                name=n,
                                value=v,
                                description=(p_desc or "").strip(),
                            )
                        )

                db.session.commit()
                flash(f"Experiment {experiment.code} created.", "success")
                return redirect(url_for("experiments.detail_experiment", experiment_id=experiment.id))

    return render_template(
        "experiments/form.html",
        experiment=None,
        strategies=strategies,
        preselected_strategy_id=preselected_strategy_id,
        suggested_code=generate_experiment_code(),
        statuses=EXPERIMENT_STATUSES,
        active_nav="experiments",
    )


@experiments_bp.route("/<int:experiment_id>")
def detail_experiment(experiment_id):
    experiment = db.get_or_404(Experiment, experiment_id)
    baseline, param_diffs = compare_with_baseline(experiment)
    return render_template(
        "experiments/detail.html",
        experiment=experiment,
        baseline=baseline,
        param_diffs=param_diffs,
        statuses=EXPERIMENT_STATUSES,
        active_nav="experiments",
    )


@experiments_bp.route("/<int:experiment_id>/edit", methods=["GET", "POST"])
def edit_experiment(experiment_id):
    experiment = db.get_or_404(Experiment, experiment_id)
    strategies = Strategy.query.filter_by(is_archived=False).order_by(Strategy.code.asc()).all()

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if not title:
            flash("Experiment title is required.", "error")
        else:
            experiment.title = title
            experiment.hypothesis = request.form.get("hypothesis", "").strip()
            experiment.changes_description = request.form.get("changes_description", "").strip()
            status = request.form.get("status", experiment.status)
            if status in EXPERIMENT_STATUSES:
                experiment.status = status
            experiment.is_baseline = request.form.get("is_baseline") == "on"
            experiment.conclusion = request.form.get("conclusion", "").strip()

            # Replace parameters cleanly
            ExperimentParameter.query.filter_by(experiment_id=experiment.id).delete()
            names = request.form.getlist("param_name[]")
            values = request.form.getlist("param_value[]")
            descs = request.form.getlist("param_desc[]")
            for p_name, p_val, p_desc in zip(names, values, descs):
                n = (p_name or "").strip()
                v = (p_val or "").strip()
                if n and v:
                    db.session.add(
                        ExperimentParameter(
                            experiment_id=experiment.id,
                            name=n,
                            value=v,
                            description=(p_desc or "").strip(),
                        )
                    )

            db.session.commit()
            flash(f"Experiment {experiment.code} updated.", "success")
            return redirect(url_for("experiments.detail_experiment", experiment_id=experiment.id))

    return render_template(
        "experiments/form.html",
        experiment=experiment,
        strategies=strategies,
        preselected_strategy_id=experiment.strategy_id,
        suggested_code=experiment.code,
        statuses=EXPERIMENT_STATUSES,
        active_nav="experiments",
    )


@experiments_bp.route("/<int:experiment_id>/archive", methods=["POST"])
def toggle_archive(experiment_id):
    experiment = db.get_or_404(Experiment, experiment_id)
    experiment.is_archived = not experiment.is_archived
    db.session.commit()
    action = "archived" if experiment.is_archived else "restored"
    flash(f"Experiment {experiment.code} has been {action}.", "success")
    return redirect(request.referrer or url_for("experiments.list_experiments"))
