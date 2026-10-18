"""Structural completeness only: never a semantic judge or hiring decision engine."""


def interview_evidence_warnings(score, evidence):
    if score is None:
        return ['INTERVIEW_NOT_SCORED']
    evidence = evidence or {}
    required = {'answer_excerpt': 'MISSING_INTERVIEW_ANSWER', 'score_reason': 'MISSING_SCORE_REASON'}
    warnings = [code for key, code in required.items() if not str(evidence.get(key) or '').strip()]
    if score >= 4 and not str(evidence.get('observation') or '').strip():
        warnings.append('HIGH_SCORE_NEEDS_OBSERVATION')
    return warnings


def manager_evidence_warnings(rationale):
    if not rationale:
        return ['LEGACY_DECISION_WITHOUT_STRUCTURED_EVIDENCE']
    warnings = list(rationale.get('source_warnings') or [])
    if not rationale.get('evidence_verified'):
        warnings.append('MANAGER_OBSERVATION_NOT_SOURCE_VERIFIED')
    if rationale.get('uncertainty'):
        warnings.append('OPEN_VERIFICATION_ITEMS')
    return warnings
