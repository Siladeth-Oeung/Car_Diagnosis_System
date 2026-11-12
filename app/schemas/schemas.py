# ---------------------------------------------------------------------------
# PLACEHOLDER. Replace this file with your original  schemas/schemas.py  .
# It only exists so the app starts; your real schemas are stricter.
# ---------------------------------------------------------------------------
facts_array_schema = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["id", "description"],
        "properties": {
            "id": {"type": "string", "minLength": 1},
            "description": {"type": "string"},
            "value": {"type": "boolean"},
            "tags": {"type": "array", "items": {"type": "string"}},
            "category": {"type": "string"},
        },
    },
}

rules_array_schema = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["id", "conditions", "conclusion"],
        "properties": {
            "id": {"type": "string", "minLength": 1},
            "conditions": {"type": "array", "items": {"type": "string"}, "minItems": 1},
            "conclusion": {"type": "string", "minLength": 1},
            "certainty": {"type": "number", "minimum": 0, "maximum": 1},
            "explain": {"type": "string"},
            "recommendation": {"type": "string"},
        },
    },
}
