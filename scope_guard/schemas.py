"""JSON schemas for each stage of the Scope Guard pipeline.

Each stage gets its own narrow schema rather than one catch-all shape. That
is deliberate: a stage that can only emit the fields relevant to its own job
cannot smuggle a verdict forward before the evidence for it exists.
"""
import json

# Stage 1 -- decompose the instruction into atomic, checkable requirements.
REQUIREMENTS_SCHEMA = {
    "type": "object",
    "properties": {
        "requirements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "text": {"type": "string"},
                    "kind": {
                        "type": "string",
                        "enum": ["change", "constraint", "test"],
                    },
                },
                "required": ["id", "text", "kind"],
            },
        }
    },
    "required": ["requirements"],
}

# Stage 2 -- for each requirement, is it satisfied by the diff?
COVERAGE_SCHEMA = {
    "type": "object",
    "properties": {
        "coverage": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "requirement_id": {"type": "string"},
                    "status": {
                        "type": "string",
                        "enum": ["satisfied", "partial", "missing"],
                    },
                    "file": {"type": ["string", "null"]},
                    "line": {"type": ["integer", "null"]},
                    "evidence": {"type": "string"},
                },
                "required": ["requirement_id", "status", "evidence"],
            },
        }
    },
    "required": ["coverage"],
}

# Stage 3 -- for each changed hunk, which requirement explains it?
ATTRIBUTION_SCHEMA = {
    "type": "object",
    "properties": {
        "attributions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "string"},
                    "line": {"type": ["integer", "null"]},
                    "change": {"type": "string"},
                    "explained_by": {"type": ["string", "null"]},
                    "rationale": {"type": "string"},
                },
                "required": ["file", "change", "explained_by", "rationale"],
            },
        }
    },
    "required": ["attributions"],
}

# Stage 4 / baseline -- the final reviewer-facing report.
REPORT_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["COMPLIANT", "SCOPE_VIOLATION"]},
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "string"},
                    "line": {"type": ["integer", "null"]},
                    "type": {"type": "string", "enum": ["over-scope", "under-scope"]},
                    "summary": {"type": "string"},
                    "evidence": {"type": "string"},
                    "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
                },
                "required": ["file", "type", "summary", "evidence"],
            },
        },
    },
    "required": ["verdict", "findings"],
}


def as_json(schema):
    return json.dumps(schema)
