import re

from flask import Blueprint, jsonify, request

from app.auth import login_required
from app.db.repositories import facts_repo, rules_repo, taxonomy_repo
from app.engine.inference import run_inference

bp = Blueprint("api", __name__)

STOP = {"the", "a", "an", "and", "or", "with", "of", "to", "in", "on", "is", "no"}


def _words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 2}


@bp.post("/api/predict")
@login_required
def predict():
    data = request.get_json(silent=True) or {}
    text = (data.get("symptoms") or "").strip()
    if not text:
        return jsonify(error="symptoms is required"), 400

    user_words = _words(text)
    facts = facts_repo.get_all()

    obs = {}
    for f in facts:
        overlap = user_words & _words(f["description"])
        obs[f["id"]] = 1.0 if overlap else 0.0

    if not any(obs.values()):
        return jsonify(predictions=[], note="No matching symptoms found"), 200

    results, _ = run_inference(rules_repo.get_all(), obs, taxonomy_repo.get_parent_map())
    results = sorted(results, key=lambda r: r["confidence"], reverse=True)[:3]

    return jsonify(predictions=[
        {"fault": r["conclusion"].replace("_", " ").title(),
         "confidence": r["confidence"],
         "advice": r.get("recommendation", "")}
        for r in results
    ])