"""Label-aware metrics. Missing outputs are excluded, with explicit coverage."""
import math


def classification(pairs):
    counts = dict(tp=0, fp=0, tn=0, fn=0)
    for expected, predicted in pairs:
        if not isinstance(expected, bool) or not isinstance(predicted, bool):
            continue
        key = ('tp' if expected else 'fp') if predicted else ('fn' if expected else 'tn')
        counts[key] += 1
    tp, fp, tn, fn = (counts[k] for k in ('tp', 'fp', 'tn', 'fn'))
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None
    return {**counts, 'evaluated': tp + fp + tn + fn, 'precision': precision,
            'recall': recall, 'f1': f1,
            'accuracy': (tp + tn) / (tp + fp + tn + fn) if tp + fp + tn + fn else None}


def percentile(values, fraction):
    values = sorted(values)
    if not values:
        return None
    return values[max(0, math.ceil(len(values) * fraction) - 1)]


def quality_summary(rows):
    valid = [r for r in rows if r.get('schema_valid')]
    pairs, skill_pairs = [], []
    for row in valid:
        pred = row.get('predicted_relevant')
        expected = row.get('expected_relevant')
        # Legacy runs stored correctness instead of the label. No guessed labels.
        if expected is None and isinstance(pred, bool) and isinstance(row.get('relevance_correct'), bool):
            expected = pred if row['relevance_correct'] else not pred
        pairs.append((expected, pred))
        for key, label in row.get('skill_labels', {}).items():
            skill_pairs.append((label, row.get('skill_predictions', {}).get(key)))
    relevance = classification(pairs)
    return {'relevance_valid_only': relevance,
            'relevance_evaluated_attempt_fraction': relevance['evaluated'] / len(rows) if rows else None,
            'skills_assessed_only': classification(skill_pairs),
            'latency_median_all_attempts': percentile([r['latency_seconds'] for r in rows], .5),
            'latency_p95_all_attempts': percentile([r['latency_seconds'] for r in rows], .95),
            'latency_p95_successes': percentile([r['latency_seconds'] for r in valid], .95),
            'metric_scope': 'Per attempt, not independent candidates. Classification excludes '
            'errors/missing labels. Read coverage and success rate alongside precision/recall.'}
