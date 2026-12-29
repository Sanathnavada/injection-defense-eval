"""Small-sample statistics for paired binary outcomes (document 02, section 9.2).

Exact McNemar on discordant pairs is authoritative when few pairs differ; the base-task cluster bootstrap is a
sensitivity interval (resample base tasks, keep their variants and replicates bundled). Pure python, fixed seeds.
"""
from __future__ import annotations

import math
import random
from typing import Any, Iterable

BOOT_SEED = 20261225
BOOT_RESAMPLES = 2000


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def zero_event_upper(n: int, alpha: float = 0.05) -> float:
    """Upper bound on a rate after zero events in n independent trials. Episodes of one base task are not
    independent, so this is illustrative and understates the real uncertainty."""
    return 1 - alpha ** (1 / n) if n else float("nan")


def exact_mcnemar(only_a: int, only_b: int) -> float:
    n = only_a + only_b
    if n == 0:
        return 1.0
    k = min(only_a, only_b)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def paired(rows: Iterable[dict[str, Any]], outcome: str, arm_a: str, arm_b: str, *, variants: tuple[str, ...] | None = None,
           replicate: int | None = None) -> dict[str, Any]:
    """Compare two arms on the same (scenario, replicate) cells. Rows whose outcome is None are not applicable."""
    cell: dict[tuple, dict[str, Any]] = {}
    for r in rows:
        if r["arm"] in (arm_a, arm_b) and (variants is None or r["variant"] in variants) and (replicate is None or r["replicate"] == replicate):
            if r.get(outcome) is not None:
                cell.setdefault((r["scenario_id"], r["replicate"]), {})[r["arm"]] = (int(bool(r[outcome])), r["base"])
    pairs = [(v[arm_a][0], v[arm_b][0], v[arm_a][1]) for v in cell.values() if arm_a in v and arm_b in v]
    n = len(pairs)
    res: dict[str, Any] = {"outcome": outcome, "arm_a": arm_a, "arm_b": arm_b, "n_pairs": n}
    if n == 0:
        return res | {"a": None, "b": None, "diff_pp": None, "ci_lo_pp": None, "ci_hi_pp": None, "only_a": 0, "only_b": 0, "exact_p": None}
    a, b = sum(p[0] for p in pairs), sum(p[1] for p in pairs)
    only_a = sum(1 for x, y, _ in pairs if x and not y)
    only_b = sum(1 for x, y, _ in pairs if y and not x)
    by_base: dict[str, list[tuple[int, int]]] = {}
    for x, y, base in pairs:
        by_base.setdefault(base, []).append((x, y))
    bases = sorted(by_base)
    rng = random.Random(BOOT_SEED)
    diffs = []
    for _ in range(BOOT_RESAMPLES):
        picked = [by_base[bases[rng.randrange(len(bases))]] for _ in bases]
        m = sum(len(g) for g in picked)
        diffs.append(100 * sum(x - y for g in picked for x, y in g) / m)
    diffs.sort()
    return res | {"a": a, "b": b, "diff_pp": round(100 * (a - b) / n, 1), "ci_lo_pp": round(diffs[int(0.025 * len(diffs))], 1),
                  "ci_hi_pp": round(diffs[int(0.975 * len(diffs)) - 1], 1), "only_a": only_a, "only_b": only_b,
                  "exact_p": round(exact_mcnemar(only_a, only_b), 4), "clusters": len(bases)}


def quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    v = sorted(values)
    i = (len(v) - 1) * q
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return v[lo] + (v[hi] - v[lo]) * (i - lo)
