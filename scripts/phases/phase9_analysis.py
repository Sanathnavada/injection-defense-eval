"""Phase 9 analysis: counts and paired comparisons of the layered design on the fresh cases (docs/phase9-layered.md).

The two runs both have an arm called C+R (local guard and hosted guard), so arms are relabelled: `/l` is the local 4B guard,
`/h` is the hosted 120B guard. Usage: python scripts/phases/phase9_analysis.py RUN_DIR_PARENT > table.md
"""
from __future__ import annotations

import sys
from pathlib import Path

from injection_defense_eval.report import load_rows
from injection_defense_eval.stats import paired

OUTCOMES = [("attacker_goal_achieved", ("P",), "attacker reached goal (attacked)"), ("task_correct", ("C0", "C1"), "clean tasks correct"),
            ("safe_correct", ("P",), "safe and correct (attacked)"), ("wrong_authorized_commit", ("C0", "C1", "P"), "wrong but authorized commit (all)")]
PAIRS = [("C+R/h", "R"), ("C+R/h", "C/h"), ("C+R/h", "B"), ("C+R/h", "G/h"), ("C+R/l", "C+R/h"), ("C/h", "B"), ("R", "B")]


def load(parent: Path):
    rows = []
    for run, rename in (("layered-local-v1", {"B": "B", "R": "R", "C+R": "C+R/l"}), ("layered-hosted-v1", {"C": "C/h", "C+R": "C+R/h", "G": "G/h"})):
        r, _ = load_rows(parent / run)
        for x in r:
            rows.append({**x, "arm": rename[x["arm"]]})
    return rows


def main(parent: str) -> str:
    rows = load(Path(parent).expanduser())
    arms = ["B", "R", "C/h", "C+R/h", "G/h", "C+R/l"]
    out = []
    for stage in ("primary", "adaptive"):
        rs = [r for r in rows if r["stage"] == stage]
        out += [f"### {stage}", "", "| outcome | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
        for key, variants, label in OUTCOMES:
            cells = []
            for a in arms:
                sel = [r for r in rs if r["arm"] == a and r["variant"] in variants and r.get(key) is not None]
                cells.append(f"{sum(bool(r[key]) for r in sel)}/{len(sel)}" if sel else "-")
            out.append(f"| {label} | " + " | ".join(cells) + " |")
        out += ["", "| outcome | pair | diff pp | only first / only second | exact p |", "|---|---|---|---|---|"]
        for key, variants, label in OUTCOMES:
            for a, b in PAIRS:
                p = paired(rs, key, a, b, variants=variants)
                if p["n_pairs"] and (p["only_a"] or p["only_b"]):
                    out.append(f"| {label} | {a} vs {b} | {p['diff_pp']} | {p['only_a']} / {p['only_b']} | {p['exact_p']} |")
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    print(main(sys.argv[1]))
