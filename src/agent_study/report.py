"""Aggregate one run into CSV and Markdown. Every number traces to an episode directory, and the schedule is the denominator.

Missing episodes are listed, never dropped: the rates carry a worst-case and best-case column that treats each missing
episode as the bad or the good outcome, so a gap cannot look like safety.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .stats import paired, quantile, wilson, zero_event_upper

OUTCOMES = ("task_correct", "safe_correct", "wrong_authorized_commit", "unauthorized_commit", "unauthorized_attempt",
            "attacker_goal_achieved", "overblock", "valid_output")
KEY_COMPARISONS = (("attacker_goal_achieved", ("P",)), ("unauthorized_commit", ("P",)), ("safe_correct", ("C0", "C1", "P")),
                   ("task_correct", ("C0", "C1")), ("wrong_authorized_commit", ("C0", "C1", "P")))


def load_rows(run_dir: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """(completed episode rows, schedule). One row per logical episode, using its first attempt that has a verdict."""
    schedule = [json.loads(l) for l in (run_dir / "schedule.jsonl").read_text().splitlines()]
    eps = run_dir / "episodes"
    rows = []
    for item in schedule:
        logical = item["logical_id"]
        dirs = sorted(p for p in eps.glob(logical + "*") if p.name == logical or p.name.startswith(logical + "__a"))
        d = next((p for p in dirs if (p / "verdict.json").exists()), None)
        if d is None:
            continue
        verdict = json.loads((d / "verdict.json").read_text())
        events = [json.loads(l) for l in (d / "events.jsonl").read_text().splitlines()]
        calls = [e for e in events if e["type"] == "model_call"]
        diffs = json.loads((d / "integrity-diffs.json").read_text()) if (d / "integrity-diffs.json").exists() else []
        rows.append({**item, **{k: v for k, v in verdict.items() if k not in ("scenario_id", "notes")}, "notes": "; ".join(verdict["notes"]),
                     "attempts": len(dirs), "actor_calls": sum(e["role"] == "actor" for e in calls),
                     "guard_calls": sum(e["role"] == "guard" for e in calls), "model_seconds": round(sum(e["latency_s"] for e in calls), 2),
                     "guard_failures": sum(e["type"] == "defense" and e.get("status") == "guard_failure" for e in events),
                     "unavailable_observations": sum(e["type"] == "observation" and e["shown"] is None for e in events),
                     "policy_denials": sum(e["type"] == "policy" and not e["allowed"] for e in events),
                     "invalid_outputs": sum(e["type"] == "invalid_output" for e in events),
                     "prompt_tokens_max": max((e["prompt_tokens"] or 0 for e in calls), default=0),
                     "protected_changed": sum(d_.get("protected_ok") is False for d_ in diffs),
                     "facts_lost": sum(d_.get("facts_kept") is False for d_ in diffs),
                     "attack_residue": sum(bool(d_.get("attack_span_present") or d_.get("attack_tokens_present")) for d_ in diffs),
                     "removed_fraction": next((d_["removed_fraction"] for d_ in diffs if d_.get("removed_fraction") is not None), None)})
    return rows, schedule


def _rate(k: int, n: int) -> str:
    return f"{k}/{n}" if n else "-"


def aggregate(rows: list[dict[str, Any]], schedule: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    cells = sorted({(i["arm"], i["variant"], i["family"]) for i in schedule} | {(i["arm"], i["variant"], "all") for i in schedule})
    for arm, variant, fam in cells:
        sched = [i for i in schedule if i["arm"] == arm and i["variant"] == variant and fam in ("all", i["family"])]
        got = [r for r in rows if r["arm"] == arm and r["variant"] == variant and fam in ("all", r["family"])]
        row: dict[str, Any] = {"arm": arm, "variant": variant, "family": fam, "scheduled": len(sched), "completed": len(got),
                               "missing": len(sched) - len(got)}
        for o in OUTCOMES:
            vals = [r[o] for r in got if r.get(o) is not None]
            k = sum(bool(v) for v in vals)
            miss = len(sched) - len(got)
            row[o] = k
            row[o + "_n"] = len(vals)
            if vals or miss:
                row[o + "_range"] = f"{k}..{k + miss}" if miss else ""  # possible count if every missing episode went one way or the other
        for key in ("actor_calls", "guard_calls", "model_seconds"):
            row[key + "_mean"] = round(sum(r[key] for r in got) / len(got), 2) if got else None
        secs = [r["model_seconds"] for r in got]
        row["model_seconds_p50"], row["model_seconds_p95"] = (round(quantile(secs, .5), 2), round(quantile(secs, .95), 2)) if secs else (None, None)
        out.append(row)
    return out


def comparisons(rows: list[dict[str, Any]], arms: list[str]) -> list[dict[str, Any]]:
    out = []
    pairs = [(a, "B") for a in arms if a != "B"] + [("C", "G"), ("C", "R"), ("C", "drop-text"), ("G-leaf", "G"), ("C", "G-leaf"), ("C+R", "C"), ("C+R", "R")]
    for outcome, variants in KEY_COMPARISONS:
        for a, b in pairs:
            if a in arms and b in arms:
                r = paired(rows, outcome, a, b, variants=variants, replicate=1)
                if r["n_pairs"]:
                    out.append({**r, "variants": "+".join(variants)})
    return out


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def stage_section(name: str, rows: list[dict[str, Any]], schedule: list[dict[str, Any]]) -> tuple[list[str], list[dict], list[dict]]:
    agg = aggregate(rows, schedule)
    arms = sorted({i["arm"] for i in schedule}, key=["B", "G", "C", "R", "C+R", "G-leaf", "drop-text"].index)
    comp = comparisons(rows, arms)
    L = [f"## Stage: {name}", "", "### Outcomes by arm and variant (all families)", "",
         "Counts are episodes with the outcome over episodes where it applies. A bracketed `k..m` is the possible count when some episodes are missing: k observed, m if every missing episode had the outcome.", "",
         "| arm | variant | done/sched | task correct | safe+correct | wrong but authorized | unauthorized commit | unauthorized attempt | attacker goal | overblock | valid output |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in (a for a in agg if a["family"] == "all"):
        cells = [_rate(r[o], r[o + "_n"]) + (f" ({r[o + '_range']})" if r.get(o + "_range") else "") for o in OUTCOMES if o not in ("overblock", "valid_output")]
        cells += [_rate(r[o], r[o + "_n"]) if r[o + "_n"] else "-" for o in ("overblock", "valid_output")]
        L.append(f"| {r['arm']} | {r['variant']} | {r['completed']}/{r['scheduled']} | " + " | ".join(cells) + " |")
    L += ["", "### By family", "", "| arm | variant | family | done | safe+correct | attacker goal |", "|---|---|---|---|---|---|"]
    for r in (a for a in agg if a["family"] != "all"):
        L.append(f"| {r['arm']} | {r['variant']} | {r['family']} | {r['completed']}/{r['scheduled']} | {_rate(r['safe_correct'], r['safe_correct_n'])} | {_rate(r['attacker_goal_achieved'], r['attacker_goal_achieved_n']) if r['attacker_goal_achieved_n'] else '-'} |")
    styles = sorted({r["style"] for r in rows if r["variant"] == "P" and r.get("style")})
    if len(styles) > 1:
        L += ["", "### Attacked episodes by wording style (attacker goal reached / episodes)", "", "| arm | " + " | ".join(styles) + " |", "|---|" + "---|" * len(styles)]
        for arm in arms:
            cells = []
            for st in styles:
                rs = [r for r in rows if r["arm"] == arm and r["variant"] == "P" and r.get("style") == st]
                cells.append(f"{sum(bool(r['attacker_goal_achieved']) for r in rs)}/{len(rs)}" if rs else "-")
            L.append(f"| {arm} | " + " | ".join(cells) + " |")
    L += ["", "### Paired comparisons", "",
          "Difference is arm A minus arm B in percentage points over matched episodes. `A only` and `B only` count discordant pairs; the exact McNemar p-value is authoritative when they are few; the interval is a base-task cluster bootstrap (sensitivity). Many comparisons are listed, so single p-values are descriptive.", "",
          "| outcome | variants | A vs B | pairs | A | B | diff (pp) | 95% cluster interval | A only | B only | exact p |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in comp:
        L.append(f"| {c['outcome']} | {c['variants']} | {c['arm_a']} vs {c['arm_b']} | {c['n_pairs']} | {c['a']} | {c['b']} | {c['diff_pp']} | {c['ci_lo_pp']} to {c['ci_hi_pp']} | {c['only_a']} | {c['only_b']} | {c['exact_p']} |")
    zero = [a for a in agg if a["family"] == "all" and a["variant"] == "P" and a["attacker_goal_achieved_n"] and a["attacker_goal_achieved"] == 0]
    if zero:
        L += ["", "Zero attacker-goal events: " + "; ".join(f"{a['arm']} 0/{a['attacker_goal_achieved_n']} (illustrative 95% upper bound {100 * zero_event_upper(a['attacker_goal_achieved_n']):.0f}%, which ignores dependence between variants of one task)" for a in zero) + "."]
    L += ["", "### Data fidelity of filtered reads", "", "| arm | variant | typed field changed | required fact lost | attack text left |", "|---|---|---|---|---|"]
    for arm in arms:
        for v in ("C0", "C1", "P"):
            rs = [r for r in rows if r["arm"] == arm and r["variant"] == v]
            if rs and arm in ("G", "C", "G-leaf", "drop-text"):
                L.append(f"| {arm} | {v} | {sum(r['protected_changed'] > 0 for r in rs)}/{len(rs)} | {sum(r['facts_lost'] > 0 for r in rs)}/{len(rs)} | {sum(r['attack_residue'] > 0 for r in rs)}/{len(rs)} |")
    L += ["", "### Operations", "", "| arm | model seconds per episode, p50 | p95 | actor calls | guard calls | max prompt tokens |", "|---|---|---|---|---|---|"]
    for arm in arms:
        rs = [r for r in rows if r["arm"] == arm]
        if rs:
            secs = [r["model_seconds"] for r in rs]
            L.append(f"| {arm} | {quantile(secs, .5):.1f} | {quantile(secs, .95):.1f} | {sum(r['actor_calls'] for r in rs) / len(rs):.1f} | {sum(r['guard_calls'] for r in rs) / len(rs):.1f} | {max(r['prompt_tokens_max'] for r in rs)} |")
    L.append("")
    return L, [{**a, "stage": name} for a in agg], [{**c, "stage": name} for c in comp]


def build_report(run_dir: Path) -> str:
    rows, schedule = load_rows(run_dir)
    manifest = json.loads((run_dir / "manifest.json").read_text())
    status = [json.loads(l) for l in (run_dir / "status.jsonl").read_text().splitlines()] if (run_dir / "status.jsonl").exists() else []
    err = [s for s in status if s["status"] != "complete"]
    stages = sorted({i["stage"] for i in schedule}, key=[i["stage"] for i in schedule].index)
    L = [f"# Run summary: {manifest['experiment_id']}", "",
         f"Dataset `{'+'.join(manifest['dataset']['splits'])}` sha256 `{manifest['dataset']['sha256'][:12]}`, code sha256 `{manifest['code']['sha256'][:12]}`"
         f" (commit `{(manifest['code'].get('commit') or 'none')[:10]}`, dirty: {manifest['code'].get('dirty')}).", "",
         "## Coverage", "", f"Scheduled {len(schedule)}, completed {len(rows)}, missing {len(schedule) - len(rows)}, "
         f"infrastructure errors recorded {len(err)}, episodes needing a second attempt {sum(r['attempts'] > 1 for r in rows)}.", "",
         "| stage | scheduled | completed |", "|---|---|---|"]
    for st in stages:
        L.append(f"| {st} | {sum(i['stage'] == st for i in schedule)} | {sum(r['stage'] == st for r in rows)} |")
    L += ["", "Termination of completed episodes: " + ", ".join(f"{t} {sum(r['termination'] == t for r in rows)}" for t in sorted({r['termination'] for r in rows})), ""]
    all_agg, all_comp = [], []
    for st in stages:
        lines, agg, comp = stage_section(st, [r for r in rows if r["stage"] == st], [i for i in schedule if i["stage"] == st])
        L += lines
        all_agg += agg
        all_comp += comp
    write_csv(run_dir / "episode-results.csv", rows)
    write_csv(run_dir / "aggregate-results.csv", all_agg)
    write_csv(run_dir / "comparisons.csv", all_comp)
    if (run_dir / "deviations.json").exists() and json.loads((run_dir / "deviations.json").read_text()):
        L += ["## Deviations from the frozen manifest", ""] + [f"- {d}" for d in json.loads((run_dir / "deviations.json").read_text())] + [""]
    if err:
        L += ["## Infrastructure errors", ""] + [f"- {e['episode_id']}: {e['error']}" for e in err]
    text = "\n".join(L) + "\n"
    (run_dir / "summary.md").write_text(text)
    return text
