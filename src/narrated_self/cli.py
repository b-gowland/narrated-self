"""The `tns` command."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .protocol import protocol_hash
from .runner import dry_run, plan_round


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tns", description="The Narrated Self")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("protocol-hash", help="Print the SHA-256 of protocol/")

    run = sub.add_parser("run", help="Send the round's prompts to every model")
    run.add_argument("--round", required=True, dest="round_id")
    run.add_argument("--models", type=Path, help="Model config (default: config/models_<round>.yaml)")
    run.add_argument("--dry-run", action="store_true", help="Print the prompt matrix and cost; no API calls")
    run.add_argument("--only", action="append", metavar="PROVIDER",
                     help="Run only this provider's model (repeatable); used to run models side by side in CI")

    smoke = sub.add_parser("smoke", help="One sample per prompt per model, saved as discarded round R-1")
    smoke.add_argument("--round", required=True, dest="round_id", help="Round whose models and prompts to use")
    smoke.add_argument("--models", type=Path, help="Model config (default: config/models_<round>.yaml)")
    smoke.add_argument("--id", default="R-1", dest="smoke_id", help="Discarded round ID to save under (default R-1)")

    mask = sub.add_parser("mask", help="Mask names in a round's outputs into data/derived/<round>/")
    mask.add_argument("--round", required=True, dest="round_id")

    an = sub.add_parser("analyse", help="Run the pre-registered measures for a round")
    an.add_argument("--round", required=True, dest="round_id")
    an.add_argument("--quick", action="store_true", help="Fewer repeats, for checking the code runs")

    site = sub.add_parser("site", help="Build site/data/<round>.json from masked outputs")
    site.add_argument("--round", required=True, dest="round_id")
    site.add_argument("--models", type=Path, help="Model config (default: config/models_<round>.yaml)")

    cmp_ = sub.add_parser("compare", help="Changes between two rounds (Q4), written to data/derived/compare/")
    cmp_.add_argument("--rounds", nargs=2, required=True, metavar=("BEFORE", "AFTER"))
    cmp_.add_argument("--quick", action="store_true", help="Fewer permutations, for checking the code runs")

    rd = sub.add_parser("read", help="AI reading: a reader model answers the checklist for each output (docs/READING.md)")
    rd.add_argument("--round", required=True, dest="round_id")
    rd.add_argument("--limit", type=int, help="Read at most this many outputs (for a cost sample)")
    rd.add_argument("--checklist", type=int, default=1, help="Checklist version (reading/checklist_v<N>.yaml)")

    cards = sub.add_parser("cards", help="Build site/data/findings.json from every round's readings and measures")

    args = parser.parse_args(argv)
    root = Path.cwd()

    if args.command == "protocol-hash":
        print(protocol_hash(root))
        return 0

    if args.command == "run":
        plan = plan_round(root, args.round_id, args.models)
        if args.only:
            from .runner import only_providers

            plan = only_providers(plan, args.only)
        if args.dry_run:
            dry_run(plan)
            return 0
        from .runner import run_round

        return run_round(root, plan)

    if args.command == "mask":
        from .masking import mask_round

        result = mask_round(root, args.round_id)
        print(f"Masked {result['outputs']} outputs ({result['substitutions']} substitutions) into data/derived/{args.round_id}/")
        return 0

    if args.command == "analyse":
        from .report import write_report

        result = write_report(root, args.round_id, quick=args.quick)
        print(f"Wrote data/derived/{args.round_id}/analysis.json, wordlist_rates.csv and "
              f"{len(result['charts'])} charts in site/findings/{args.round_id}/")
        return 0

    if args.command == "compare":
        from .compare import write_compare

        out = write_compare(root, *args.rounds, permutations=200 if args.quick else 10_000)
        print(f"Wrote {out.relative_to(root).as_posix()}")
        return 0

    if args.command == "site":
        from .site_export import write_site_data

        out = write_site_data(root, args.round_id, args.models)
        print(f"Wrote {out.relative_to(root).as_posix()}")
        return 0

    if args.command == "read":
        if not os.environ.get("OPENROUTER_API_KEY"):
            print("OPENROUTER_API_KEY is not set.", file=sys.stderr)
            return 2
        from .reading import read_round

        result = read_round(root, args.round_id, version=args.checklist, limit=args.limit)
        return 1 if result["failed"] else 0

    if args.command == "cards":
        from .cards import write_findings

        out = write_findings(root)
        print(f"Wrote {out.relative_to(root).as_posix()}")
        return 0

    if args.command == "smoke":
        from .runner import run_round
        from .smoke import smoke_plan, summarise

        plan = smoke_plan(plan_round(root, args.round_id, args.models), args.smoke_id)
        code = run_round(root, plan)
        summarise(root, plan)
        return code

    return 1


if __name__ == "__main__":
    sys.exit(main())
