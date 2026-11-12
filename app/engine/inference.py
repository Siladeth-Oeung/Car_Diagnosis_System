"""Pure expert-system logic: no Flask, no database. Easy to unit-test."""


def clamp01(x) -> float:
    try:
        value = float(x)
        # values given as percentages (1 < v <= 100) are converted to 0..1
        if 0 <= value <= 100 and value > 1:
            value = value / 100.0
        return max(0.0, min(1.0, value))
    except Exception:
        return 0.0


def ancestors(concept: str, parent_map: dict):
    seen = set()
    cur = concept
    while cur in parent_map:
        parent = parent_map[cur]
        if parent in seen:
            break
        seen.add(parent)
        yield parent
        cur = parent


def expand_observations(obs_conf: dict, parent_map: dict) -> dict:
    """Propagate each observation's confidence up the taxonomy (max wins)."""
    if not parent_map:
        return dict(obs_conf)
    expanded = dict(obs_conf)
    for fid, conf in list(obs_conf.items()):
        for anc in ancestors(fid, parent_map):
            expanded[anc] = max(expanded.get(anc, 0.0), conf)
    return expanded


def evaluate_rule(rule: dict, obs_conf: dict):
    """A rule fires when every condition has confidence > 0; score = min * certainty."""
    cond_ids = rule.get("conditions", [])
    if not cond_ids:
        return (False, 0.0)
    scores = [clamp01(obs_conf.get(cid, 0.0)) for cid in cond_ids]
    if min(scores) <= 0.0:
        return (False, 0.0)
    return (True, min(scores) * clamp01(rule.get("certainty", 1.0)))


def run_inference(rules: list, obs_conf: dict, parent_map: dict):
    """Returns (results sorted by confidence desc, expanded_observations)."""
    expanded = expand_observations(obs_conf, parent_map)
    results = []
    for rule in rules:
        fired, confidence = evaluate_rule(rule, expanded)
        if fired:
            results.append(
                {
                    "rule_id": rule["id"],
                    "conclusion": rule["conclusion"],
                    "confidence": confidence,
                    "explanation": rule.get("explain", ""),
                    "triggered_conditions": rule["conditions"],
                    "recommendation": rule.get("recommendation", ""),
                    "severity": rule.get("severity", "medium"),
                }
            )
    results.sort(key=lambda r: r["confidence"], reverse=True)
    return results, expanded
