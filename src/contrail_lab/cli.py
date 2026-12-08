import argparse
from pathlib import Path
import json
import pandas as pd
from .benchmark import create_report
from .spatial import aggregate_spatial
from .incentives import Policy, record_assessment


def main():
    p = argparse.ArgumentParser(description="Contrail research and policy prototypes")
    sub = p.add_subparsers(dest="command", required=True)
    b = sub.add_parser("benchmark")
    b.add_argument("--input", default="data/reference/contrailbench_v1_benchmarks.csv")
    b.add_argument("--output", default="reports/benchmark")
    b.add_argument("--exposure-cap", type=float, default=.10)
    s = sub.add_parser("spatial-demo")
    s.add_argument("--input", default="data/synthetic/spatial_contributions.csv")
    s.add_argument("--output", default="reports/demo/spatial_bins.csv")
    s.add_argument("--min-days", type=int, default=3)
    c = sub.add_parser("credit-demo")
    c.add_argument("--input", default="data/synthetic/verified_assessments.json")
    c.add_argument("--output", default="reports/demo")
    args = p.parse_args()
    if args.command == "benchmark":
        print(create_report(args.input, args.output, args.exposure_cap))
    elif args.command == "spatial-demo":
        target = Path(args.output); target.parent.mkdir(parents=True, exist_ok=True)
        aggregate_spatial(pd.read_csv(args.input), min_days=args.min_days).to_csv(target, index=False)
        print(f"SYNTHETIC spatial demonstration: {target}")
    else:
        out = Path(args.output); out.mkdir(parents=True, exist_ok=True)
        results = [record_assessment(str(out / "simulation_ledger.sqlite"), e, Policy())
                   for e in json.loads(Path(args.input).read_text())]
        (out / "simulated_credits.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"SYNTHETIC incentive simulation: {out / 'simulated_credits.json'}")


if __name__ == "__main__":
    main()
