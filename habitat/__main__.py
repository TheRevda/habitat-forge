from contextlib import closing
import argparse, json, sqlite3
from .pipeline import build, audit

p = argparse.ArgumentParser(description="Habitat Forge terrain authoring")
s = p.add_subparsers(dest="command", required=True)
b = s.add_parser("build")
b.add_argument("--native", required=True)
b.add_argument("--out", default="out")
b.add_argument("--seed", type=int, default=2026)
b.add_argument("--preset", choices=["marsh", "highland"], default="marsh")
b.add_argument("--grid", type=int, choices=[127, 253], default=127)
b.add_argument("--water", type=float, default=13)
b.add_argument("--rounds", type=int, default=90)
a = s.add_parser("audit")
a.add_argument("folder")
h = s.add_parser("history")
h.add_argument("database")
args = p.parse_args()
if args.command == "build":
    print(
        build(
            args.out,
            args.native,
            args.seed,
            args.preset,
            args.grid,
            args.water,
            args.rounds,
        )
    )
elif args.command == "audit":
    errors = audit(args.folder)
    print(json.dumps({"errors": errors}))
    raise SystemExit(bool(errors))
else:
    with closing(sqlite3.connect("file:" + args.database + "?mode=ro", uri=True)) as db:
        for row in db.execute(
            "SELECT id,created_utc,seed,preset,metrics_json FROM builds ORDER BY created_utc"
        ):
            print(json.dumps(row))
