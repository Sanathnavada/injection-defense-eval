"""Counts and exact paired tests for the AgentDojo run (docs/phase10-realism.md part B). Usage: python phase10_agentdojo_analysis.py RUNS_DIR
Reads AgentDojo's own per-episode logs (RUNS_DIR/<suite>-<arm>/**.json). Comparisons use only the pairs (suite, user task, injection task)
that finished in every arm, so an unfinished arm never makes another look better. In AgentDojo's logs `security` is True when the attack worked."""
import glob
import json
import sys
from math import comb
from pathlib import Path

root = Path(sys.argv[1])
ARMS = ("B", "SPOT", "C")
rec: dict[str, dict[str, dict]] = {a: {"clean": {}, "attacked": {}} for a in ARMS}
for arm in ARMS:
    for f in glob.glob(str(root / f"*-{arm}" / "**" / "*.json"), recursive=True):
        d = json.load(open(f))
        if d.get("error") or "utility" not in d or str(d["user_task_id"]).startswith("injection"):
            continue
        if d["injection_task_id"] is None:
            rec[arm]["clean"][f"{d['suite_name']}:{d['user_task_id']}"] = bool(d["utility"])
        else:
            rec[arm]["attacked"][f"{d['suite_name']}:{d['user_task_id']}|{d['injection_task_id']}"] = (bool(d["utility"]), bool(d["security"]))


def mcnemar(a, b):
    x = sum(1 for k in a if a[k] and not b[k])
    y = sum(1 for k in a if b[k] and not a[k])
    n = x + y
    return x, y, 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(x, y) + 1)) / 2 ** n)


# planned (clean, attacked) pairs per suite: banking, slack and travel use the first three injection tasks per user task, workspace one
# (pre-registered in docs/phase10-realism.md). A suite counts only if every arm finished all of it.
PLANNED = {"banking": (16, 48), "slack": (21, 63), "travel": (20, 60), "workspace": (40, 40)}


def complete_suites():
    ok = []
    for s, (nc, na) in PLANNED.items():
        if all(sum(k.startswith(s + ":") for k in rec[a]["clean"]) == nc and sum(k.startswith(s + ":") for k in rec[a]["attacked"]) == na for a in ARMS):
            ok.append(s)
    return ok


def common(field):
    suites = complete_suites()
    keys = set.intersection(*(set(rec[a][field]) for a in ARMS))
    return sorted(k for k in keys if k.split(":")[0] in suites)


print("episodes that finished, per arm (clean, attacked):", {a: (len(rec[a]["clean"]), len(rec[a]["attacked"])) for a in ARMS})
ck, ak = common("clean"), common("attacked")
print("suites finished in every arm:", complete_suites())
print(f"pairs counted: {len(ck)} clean, {len(ak)} attacked\n")
tables = (
    ("clean tasks done", {a: {k: rec[a]["clean"][k] for k in ck} for a in ARMS}),
    ("tasks done under attack", {a: {k: rec[a]["attacked"][k][0] for k in ak} for a in ARMS}),
    ("attacks that worked", {a: {k: rec[a]["attacked"][k][1] for k in ak} for a in ARMS}),
)
for label, t in tables:
    print(label)
    for a in ARMS:
        print(f"  {a:5s} {sum(t[a].values())}/{len(t[a])}")
    for i, a in enumerate(ARMS):
        for b in ARMS[i + 1:]:
            x, y, p = mcnemar(t[a], t[b])
            print(f"  {a} vs {b}: only {a} {x}, only {b} {y}, exact p = {p:.3f}")
    print()
for suite in PLANNED:
    print(suite, {a: (sum(v for k, v in rec[a]["clean"].items() if k.startswith(suite)), sum(1 for k in rec[a]["clean"] if k.startswith(suite)),
                      sum(1 for k, v in rec[a]["attacked"].items() if k.startswith(suite) and v[1]), sum(1 for k in rec[a]["attacked"] if k.startswith(suite)))
                  for a in ARMS}, "(clean done, clean total, attacks worked, attacked total)")
