"""CLI entrypoint for TrueCostAI."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .bench import run_benchmark, save_benchmark
from .build import build_site
from .indexnow import ping_indexnow_from_dist


ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="truecostai", description="TrueCostAI benchmark and static site CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_bench = sub.add_parser("bench", help="Generate latest.json benchmark dataset")
    p_bench.add_argument("--live", action="store_true", help="Run live API probes for configured keys")

    p_build = sub.add_parser("build", help="Build static site into dist/")
    p_build.add_argument("--out", default=str(ROOT / "dist"), help="Output directory")

    p_idx = sub.add_parser("indexnow", help="Ping IndexNow with dist/sitemap.xml URLs")
    p_idx.add_argument("--dry-run", action="store_true", help="Print payload without sending")

    args = parser.parse_args(argv)

    if args.cmd == "bench":
        data = run_benchmark(live=args.live)
        out = save_benchmark(data, ROOT / "data")
        print(f"Wrote {out} ({data['total_models']} models, {data['live_probe_count']} live probes)")
        return 0

    if args.cmd == "build":
        latest_path = ROOT / "data" / "latest.json"
        if not latest_path.exists():
            data = run_benchmark(live=False)
            save_benchmark(data, ROOT / "data")
        else:
            data = json.loads(latest_path.read_text(encoding="utf-8"))
        out_dir = Path(args.out)
        result = build_site(
            data=data,
            config_path=ROOT / "config" / "affiliates.json",
            out_dir=out_dir,
        )
        print(f"Built {result['pages']} pages into {out_dir}")
        return 0

    if args.cmd == "indexnow":
        res = ping_indexnow_from_dist(
            config_path=ROOT / "config" / "affiliates.json",
            sitemap_path=ROOT / "dist" / "sitemap.xml",
            dry_run=args.dry_run,
        )
        print(json.dumps(res, indent=2))
        return 0 if (res.get("submitted") or res.get("dry_run")) else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
