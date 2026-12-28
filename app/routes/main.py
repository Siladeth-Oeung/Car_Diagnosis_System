from flask import Blueprint, g, jsonify, redirect, render_template, url_for
from pathlib import Path
from flask import current_app, render_template
from app.auth import login_required
from app.db.repositories import facts_repo, rules_repo, taxonomy_repo
from app.services import taxonomy_service

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    return render_template(
        "main/home.html",
        facts_count=facts_repo.count(),
        rules_count=rules_repo.count(),
        stats=taxonomy_service.stats(),
    )


@bp.route("/dashboard")
@login_required
def dashboard():
    # the old dashboard.html never existed in the project; the home page is the dashboard
    return redirect(url_for("main.home"))


@bp.get("/readme")
def readme():
    readme_path = Path(current_app.root_path).parent / "README.md"

    if not readme_path.exists():
        return "README.md not found", 404

    content = readme_path.read_text(encoding="utf-8")

    return render_template(
        "main/readme.html",
        readme_content=content
    )


@bp.get("/debug")
@login_required
def debug_stats():
    taxonomy = taxonomy_repo.get_parent_map()
    return jsonify(
        {
            "stats": taxonomy_service.stats(),
            "facts_count": facts_repo.count(),
            "taxonomy_keys": list(taxonomy)[:5] if taxonomy else "គ្មាន taxonomy",
        }
    )
