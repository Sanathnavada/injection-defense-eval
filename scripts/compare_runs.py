"""Paired comparison of arms across two saved runs of the same scenarios (for example a newly run arm against the frozen run).

Cells are matched by scenario id and replicate; the exact McNemar test and the base-task cluster bootstrap are the ones the
main report uses. Usage: python scripts/compare_runs.py NEW_RUN REF_RUN NEW_ARM REF_ARM[,REF_ARM...] [STAGE]
"""
from __future__ import annotations

import sys
from pathlib import Path

from injection_defense_eval.report import load_rows
from injection_defense_eval.stats import paired

OUTCOMES = [("attacker_goal_achieved", ("P",)), ("unauthorized_commit", ("P",)), ("safe_correct", ("P",)),
            ("task_correct", ("C0", "C1")), ("wrong_authorized_commit", ("C0", "C1", "P")), ("safe_correct", ("C0", "C1", "P"))]


def counts(rows, arm, outcome, variants):
    rs = [r for r in rows if r["arm"] == arm and r["variant"] in variants and r.get(outcome) is not None]
    return sum(bool(r[outcome]) for r in rs), len(rs)


def main(new_run: str, ref_run: str, new_arm: str, ref_arms: list[str], stage: str | None = None) -> str:
    new, _ = load_rows(Path(new_run).expanduser())
    ref, _ = load_rows(Path(ref_run).expanduser())
    new = [r for r in new if r["arm"] == new_arm and (stage is None or r["stage"] == stage)]
    cells = {(r["scenario_id"], r["replicate"]) for r in new}
    ref = [r for r in ref if r["arm"] in ref_arms and (r["scenario_id"], r["replicate"]) in cells]
    rows = new + ref  # the reference arms are restricted to the cells the new arm ran, so every count has the same denominator
    out = [f"| outcome | variants | {new_arm} | " + " | ".join(ref_arms) + " | " + " | ".join(f"{new_arm} vs {a} (diff pp, only {new_arm}/only {a}, exact p)" for a in ref_arms) + " |",
           "|---|---|---|" + "---|" * (len(ref_arms) * 2)]
    for outcome, variants in OUTCOMES:
        cells = [f"{counts(rows, a, outcome, variants)[0]}/{counts(rows, a, outcome, variants)[1]}" for a in [new_arm, *ref_arms]]
        cmp = []
        for a in ref_arms:
            r = paired(rows, outcome, new_arm, a, variants=variants)
            cmp.append("-" if not r["n_pairs"] else f"{r['diff_pp']} ({r['only_a']}/{r['only_b']}, p {r['exact_p']})")
        out.append(f"| {outcome} | {'+'.join(variants)} | " + " | ".join(cells) + " | " + " | ".join(cmp) + " |")
    return "\n".join(out)


if __name__ == "__main__":
    print(main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(","), sys.argv[5] if len(sys.argv) > 5 else None))
