import json
from pathlib import Path

from src.services.competency_rubric import LEVEL_RUBRIC


def test_frontend_level_rubric_matches_backend() -> None:
    source = (Path(__file__).parents[1] / "frontend/src/data/levelRubric.js").read_text(encoding="utf-8")
    payload = source.removeprefix("export const levelRubric = ").removesuffix(";\n")

    assert json.loads(payload) == LEVEL_RUBRIC
