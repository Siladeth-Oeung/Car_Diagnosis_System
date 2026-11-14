from datetime import datetime

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from app.auth import login_required
from app.db.repositories import facts_repo, history_repo, rules_repo, taxonomy_repo
from app.engine.inference import clamp01, run_inference

bp = Blueprint("inference", __name__)

SESSION_KEYS = ("obs_conf", "results", "expanded_obs")


@bp.route("/infer", methods=["GET", "POST"])
@login_required
def infer():
    active_facts = facts_repo.get_all()

    if request.method == "POST":
        try:
            obs_conf = {}
            for fact in active_facts:
                fid = fact["id"]
                obs_conf[fid] = clamp01(request.form.get(f"conf_{fid}", "0.0"))

            results, expanded_obs = run_inference(
                rules_repo.get_all(), obs_conf, taxonomy_repo.get_parent_map()
            )

            session["obs_conf"] = obs_conf
            session["results"] = results
            session["expanded_obs"] = expanded_obs
            session.modified = True

            try:
                history_repo.add(
                    {
                        "timestamp": datetime.now().isoformat(timespec="seconds"),
                        "observations": obs_conf,
                        "expanded_obs": expanded_obs,
                        "results": results,
                    },
                    user_id=g.current_user.id,
                    username=g.current_user.username,
                )
                flash("បានបញ្ចប់ការវិនិច្ឆ័យ និងបានរក្សាទុកក្នុងប្រវត្តិ", "success")
            except Exception:
                import traceback
                traceback.print_exc()
                flash("បានបញ្ចប់ការវិនិច្ឆ័យ ប៉ុន្តែមិនអាចរក្សាទុកក្នុងប្រវត្តិ", "warning")

            return render_template(
                "inference/infer.html",
                facts=active_facts, obs_conf=obs_conf, results=results, expanded_obs=expanded_obs,
            )
        except Exception as e:
            flash(f"កំហុសក្នុងការសន្និដ្ឋាន: {e}", "danger")
            return redirect(url_for("inference.infer"))

    return render_template(
        "inference/infer.html",
        facts=active_facts,
        obs_conf=session.get("obs_conf", {}),
        results=session.get("results", []),
        expanded_obs=session.get("expanded_obs", {}),
    )


@bp.route("/reset_inference", methods=["POST"])
@login_required
def reset_inference():
    for key in SESSION_KEYS:
        session.pop(key, None)
    session.modified = True
    flash("បានកំណត់ឡើងវិញនូវតម្លៃជឿជាក់ និងលទ្ធផលទាំងអស់", "success")
    return redirect(url_for("inference.infer"))
