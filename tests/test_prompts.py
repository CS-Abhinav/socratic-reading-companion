"""Guards the study: the Phase 1 prompts must not change until the study is reported.

If you change them on purpose (after the study), update the hashes and say so
in the README, because results from before and after are no longer comparable.
"""
import hashlib
import json

from reader.prompts import (BASELINE, BASELINE_INSTRUCTIONS, COMPANION, READER, STUDY,
                            STUDY_COMPANION_INSTRUCTIONS, STUDY_LABELS, companion_schema,
                            schema_for, system_prompt)
from reader.texts import load_builtin


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def test_study_prompts_are_frozen():
    assert sha(STUDY_COMPANION_INSTRUCTIONS) == "65047ae66e498849"
    assert sha(BASELINE_INSTRUCTIONS) == "1fd3d5775a8e1f64"
    assert sha(json.dumps(companion_schema(STUDY_LABELS), sort_keys=True)) == "6d489bb1711d234a"


def test_versions_pick_the_right_prompt():
    text = load_builtin("the_bet")
    assert system_prompt(COMPANION, text, STUDY).startswith(STUDY_COMPANION_INSTRUCTIONS)
    assert system_prompt(COMPANION, text, READER).startswith("You are Marginalia")
    assert system_prompt(BASELINE, text, READER).startswith(BASELINE_INSTRUCTIONS)
    assert "context" not in schema_for(STUDY)["properties"]["segments"]["items"]["properties"]["label"]["enum"]
    assert "context" in schema_for(READER)["properties"]["segments"]["items"]["properties"]["label"]["enum"]
