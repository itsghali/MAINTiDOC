"""Pure, deterministic scheduling calibration; never used to change relevance scores."""
from math import isclose, isfinite
from statistics import median

BATCHES = (2, 4, 8)
BASELINE = 4
MIN_GAIN = 0.10


def stable_rank(scores):
    return sorted(range(len(scores)), key=lambda i: -scores[i])


def equivalent(reference, candidate):
    return (bool(reference) and len(reference) == len(candidate)
            and all(isfinite(x) for x in [*reference, *candidate])
            and all(isclose(a, b, rel_tol=1e-4, abs_tol=1e-3)
                    for a, b in zip(reference, candidate, strict=True))
            and stable_rank(reference) == stable_rank(candidate))


def choose(rows, *, expected_cases, repetitions=2):
    """Compare paired warm timings only; incomplete or unstable runs are rejected."""
    expected = {(case, repeat, batch) for case in expected_cases
                for repeat in range(repetitions) for batch in BATCHES}
    by_key = {(r['case'], r['repeat'], r['batch']): r for r in rows}
    if not expected or len(by_key) != len(rows) or set(by_key) != expected:
        raise ValueError('INCOMPLETE_CALIBRATION')
    if any(not isfinite(r['seconds']) or r['seconds'] <= 0 for r in rows):
        raise ValueError('INVALID_TIMING')
    summary = {}
    for batch in BATCHES:
        ratios = []
        valid = True
        for case in expected_cases:
            reference = by_key[case, 0, BASELINE]['scores']
            for repeat in range(repetitions):
                r = by_key[case, repeat, batch]
                base = by_key[case, repeat, BASELINE]
                valid = valid and equivalent(reference, r['scores'])
                ratios.append(r['seconds'] / base['seconds'])
        summary[str(batch)] = dict(equivalent=valid, median_paired_ratio=median(ratios),
                                   worst_paired_ratio=max(ratios))
    if not summary[str(BASELINE)]['equivalent']:
        raise ValueError('UNSTABLE_BASELINE')
    # Prevent a misleading median gain from masking a major slowdown on one case.
    qualified = [b for b in BATCHES if b != BASELINE and summary[str(b)]['equivalent']
                 and summary[str(b)]['median_paired_ratio'] <= 1 - MIN_GAIN
                 and summary[str(b)]['worst_paired_ratio'] <= 1.10]
    selected = min(qualified, key=lambda b: (summary[str(b)]['median_paired_ratio'], b)) if qualified else BASELINE
    return selected, summary
