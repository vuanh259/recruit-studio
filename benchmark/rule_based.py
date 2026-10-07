"""Deliberately simple, deterministic keyword baseline; no AI or gold labels."""
import re

from src.models.matching import MatchAnalysisResponse

SKILLS = ("Python", "PostgreSQL", "SQL", "Docker", "JavaScript", "TypeScript",
          "React", "FastAPI", "Java", "Git", "AWS", "Photoshop", "Illustrator")


def mentions(text, skill):
    return bool(re.search(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", text, re.I))


def assess(jd_text, cv_text):
    skills = [s for s in SKILLS if mentions(jd_text, s)]
    sentences = re.split(r"(?<=[.!?])\s+|\n+", cv_text)
    assessments = []
    for skill in skills:
        quotes = [s for s in sentences if mentions(s, skill)
                  and not re.search(r"\b(no|not|without|never)\b|chưa|không", s, re.I)]
        assessments.append({"requirement": skill, "matched": bool(quotes),
                            "method": "exact" if quotes else "none",
                            "evidence": [{"text": q} for q in quotes[:1]]})
    score = 100 * sum(s["matched"] for s in assessments) / len(skills) if skills else 0
    return MatchAnalysisResponse(
        scoring_version="keyword-coverage-v1", fit_score=score,
        match_tier="high" if score >= 70 else "low",
        recommendation="review" if score >= 70 else "insufficient_keyword_coverage",
        required_skills_coverage=score, skill_assessments=assessments,
        explanation="Baseline từ khóa: tỷ lệ kỹ năng trong từ điển xuất hiện trong CV; "
                    "không phân biệt bắt buộc/ưu tiên, không chấm kinh nghiệm hoặc học vấn.",
    )
