"""Three-seed summary (seeds 42/43/44) of the frozen KT variants, for the paper's Table 1.

Seed 42 of every variant is the frozen run in runs/ (runs/comparison.json). Seeds 43/44:
  skill_only, skill_item                         -> runs_seeds/<variant>/seed4{3,4}/   (run_lumi_seeds.sh)
  skill_item_content, skill_item_content_option  -> runs_tune3/<variant>/idG3_seed4{3,4}/ (tune_lumi_phase3.sh)

Every number uses the same checkpoint view as the paper (by_joint: 0.5 x val AUC + 0.5 x
cold-item AUC). Before summarizing, each seed run's config.json is checked against the frozen
run's config: everything except seed and output paths must match, or the script stops.

Usage:  python summarize_seeds.py            (writes runs_seeds/seed_summary.json)
"""

import json
import statistics as st
from pathlib import Path

HERE = Path(__file__).parent
SOURCES = {
    "skill_only": ("runs_seeds", ("seed43", "seed44")),
    "skill_item": ("runs_seeds", ("seed43", "seed44")),
    "skill_item_content": ("runs_tune3", ("idG3_seed43", "idG3_seed44")),
    "skill_item_content_option": ("runs_tune3", ("idG3_seed43", "idG3_seed44")),
}
METRICS = [("val", "auc"), ("test_warm", "auc"), ("test_warm", "brier"),
           ("test_cold_item", "auc"), ("test_cold_item", "brier")]
# Fields that legitimately differ between replicate runs.
IGNORE = {"seed", "out_dir"}


def view(run):
    j = run["by_joint"]
    return {f"{split}_{m}": j[split][m] for split, m in METRICS} | {"epoch": j["epoch"]}


def check_config(variant, frozen, other, name):
    diff = {k: (frozen.get(k), other.get(k)) for k in set(frozen) | set(other)
            if k not in IGNORE and frozen.get(k) != other.get(k)}
    if diff:
        raise SystemExit(f"{variant}/{name}: config differs from the frozen run: {diff}")
    if other.get("seed") == frozen.get("seed"):
        raise SystemExit(f"{variant}/{name}: same seed as the frozen run")


def main():
    comparison = json.loads((HERE / "runs" / "comparison.json").read_text(encoding="utf-8"))
    out = {}
    for variant, (folder, names) in SOURCES.items():
        frozen_cfg = json.loads((HERE / "runs" / variant / "config.json").read_text(encoding="utf-8"))
        tuning = json.loads((HERE / folder / variant / "tuning_comparison.json").read_text(encoding="utf-8"))
        runs = {f"seed{frozen_cfg['seed']}": view(comparison[variant])}
        for name in names:
            cfg = json.loads((HERE / folder / variant / name / "config.json").read_text(encoding="utf-8"))
            check_config(variant, frozen_cfg, cfg, name)
            runs[f"seed{cfg['seed']}"] = view(tuning["configs"][name])
        summary = {}
        for key in runs["seed42"]:
            if key == "epoch":
                continue
            vals = [r[key] for r in runs.values()]
            summary[key] = {"mean": st.mean(vals), "sd": st.stdev(vals), "min": min(vals), "max": max(vals)}
        out[variant] = {"seeds": runs, "summary": summary}
        print(variant)
        for key, s in summary.items():
            print(f"  {key:22s} {s['mean']:.3f} +/- {s['sd']:.3f}   (range {s['min']:.4f}-{s['max']:.4f})")
    dest = HERE / "runs_seeds" / "seed_summary.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("wrote", dest)


if __name__ == "__main__":
    main()
