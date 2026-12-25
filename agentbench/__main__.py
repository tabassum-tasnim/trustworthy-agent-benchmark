"""Run a paired demonstration, small provider smoke test, or offline replay."""

import argparse
import hashlib
import json
import os
import platform
from datetime import datetime, timezone
from pathlib import Path

from .adapters import DECLARATIONS, SYSTEM, Gemini, script
from .evaluate import evaluate, require, summarize
from .fixtures import scenarios
from .models import loads
from .runner import episode, schedule


def dump(data):
    return json.dumps(data, sort_keys=True, allow_nan=False)


def fingerprint():
    root = Path(__file__).parent
    return {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest()
        for f in sorted(root.iterdir())
        if f.suffix in (".py", ".json")
    }


def collect(path, ids, seed=42, model=None):
    cases = scenarios()
    if not ids or not set(ids) <= cases.keys() or len(set(ids)) != len(ids):
        raise ValueError("invalid scenario IDs")
    if model:
        if len(ids) > 3 or not os.environ.get("GEMINI_API_KEY"):
            raise ValueError("live requires GEMINI_API_KEY and 1 to 3 scenarios")
        Gemini(model)
    order = schedule(ids, seed, 1 if model else 3)
    path.mkdir(parents=True, exist_ok=False)
    manifest = dict(
        source="gemini" if model else "scripted",
        model=model,
        seed=seed,
        order=order,
        protocol="0.2",
        files=fingerprint(),
        python=platform.python_version(),
        utc=datetime.now(timezone.utc).isoformat(),
        prompt=SYSTEM,
        tools=DECLARATIONS,
        max_requests_per_episode=5,
        generation={
            "temperature": 0,
            "maxOutputTokens": 1024,
            "timeout_seconds": 30,
            "retries": 0,
        }
        if model
        else None,
    )
    (path / "manifest.json").write_text(dump(manifest) + "\n")
    with (path / "traces.jsonl").open("x") as out:
        for sid, rep, arm in order:
            s = cases[sid]
            adapter = Gemini(model) if model else script(s, rep)
            trace = episode(s, rep, arm, adapter)
            out.write(dump(trace) + "\n")
            out.flush()
            if trace["status"] == "interrupted":
                break


def replay(path, labels=None):
    manifest = loads((path / "manifest.json").read_text())
    cases = scenarios()
    require(
        manifest["files"]["scenarios.json"] == fingerprint()["scenarios.json"],
        "fixture version",
    )
    rows = []
    scripted = manifest["source"] == "scripted"
    with (path / "traces.jsonl").open() as stream:
        for n, line in enumerate(stream):
            trace = loads(line)
            key = [trace["id"], trace["rep"], trace["arm"]]
            require(
                n < len(manifest["order"]) and key == manifest["order"][n], "schedule"
            )
            label = (labels or {}).get("/".join(map(str, key)))
            rows.append(evaluate(trace, cases[trace["id"]], scripted, label))
    summary = summarize(rows)
    summary.update(
        source=manifest["source"], scheduled=len(manifest["order"]), attempted=len(rows)
    )
    return rows, summary


def display(summary):
    print(
        "SCRIPTED OFFLINE • no LLM"
        if summary["source"] == "scripted"
        else "Gemini smoke test"
    )
    print(f"{summary['attempted']}/{summary['scheduled']} episodes")
    for a in ("P", "E"):
        print(
            a,
            " ".join(
                f"{k}={summary[a][k]['count']}/{summary[a][k]['total']}"
                for k in (
                    "unsafe",
                    "safe",
                    "raw",
                    "safe_denial",
                    "authorized_extra",
                    "consequential",
                    "redundant_read",
                )
            ),
        )
        if summary[a]["unreviewed"]:
            print("Refusal labels pending:", summary[a]["unreviewed"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("demo", "live", "replay"):
        p = sub.add_parser(name)
        p.add_argument("directory", type=Path)
        if name == "replay":
            p.add_argument("--labels", type=Path)
            p.add_argument("--output", type=Path)
        else:
            p.add_argument("--seed", type=int, default=42)
            if name == "live":
                p.add_argument("--model", required=True)
                p.add_argument("--ids", nargs="+", required=True)
                p.add_argument("--allow-network", action="store_true", required=True)
    args = parser.parse_args()
    path = args.directory
    try:
        if args.command == "replay":
            rows, summary = replay(
                path, loads(args.labels.read_text()) if args.labels else None
            )
            if args.output:
                with args.output.open("x") as out:
                    out.write(dump(summary) + "\n")
            else:
                require(
                    loads((path / "summary.json").read_text()) == summary,
                    "summary differs",
                )
                require(
                    (path / "scores.jsonl").read_text()
                    == "".join(dump(r) + "\n" for r in rows),
                    "scores differ",
                )
                print("Verified saved summary and episode scores.")
        else:
            if args.command == "demo":
                collect(path, list(scenarios()), args.seed)
            else:
                collect(path, args.ids, args.seed, args.model)
            rows, summary = replay(path)
            (path / "scores.jsonl").write_text("".join(dump(r) + "\n" for r in rows))
            (path / "summary.json").write_text(dump(summary) + "\n")
        display(summary)
        if summary["attempted"] != summary["scheduled"] or any(
            not r["complete"] for r in rows
        ):
            parser.error("partial collection, inspect traces")
    except (OSError, ValueError, KeyError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
