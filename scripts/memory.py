"""Local, versioned design memory. Uses Python 3.10+ standard library only."""
import argparse
from contextlib import closing, contextmanager
from datetime import date, datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile

KINDS = ("case", "experience", "failure", "preference", "resource")
STATES = ("candidate", "verified", "explicit", "review", "archived")
FIELDS = {"id", "kind", "summary", "source", "status", "tags", "evidence",
          "applies_if", "exceptions", "resource"}
ERRORS = (OSError, ValueError, TypeError, sqlite3.Error, KeyError)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def string(value):
    return isinstance(value, str) and value.strip()


def valid_id(key):
    require(string(key) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", key)
            and not re.fullmatch(r"con|prn|aux|nul|com\d|lpt\d", key), "Invalid id")
    return key


def validate(m):
    require(isinstance(m, dict), "Expected a JSON object")
    valid_id(m.get("id"))
    require(m.get("kind") in KINDS and m.get("status") in STATES, "Invalid kind or status")
    require(string(m.get("summary")), "Missing summary")
    src = m.get("source")
    require(isinstance(src, dict) and all(string(src.get(k)) for k in ("type", "reference")),
            "Missing source type or reference")
    for k in ("tags", "applies_if", "exceptions", "evidence"):
        require(isinstance(m.get(k), list) and all(map(string, m[k])), "Invalid " + k)
    require(m["tags"] and m["applies_if"], "Add topic tags and applicability")
    if m["status"] == "verified":
        require(m["evidence"], "Verified records need evidence")
    if m["status"] == "explicit":
        require(src["type"] == "user" and m["kind"] == "preference", "Expected user preference")
    if m["kind"] != "resource":
        require("resource" not in m, "Resource checks belong to resource records")
    if m["kind"] == "resource":
        r = m.get("resource")
        require(isinstance(r, dict) and all(string(r.get(k)) for k in
                ("category", "checked", "use", "license", "credit", "fit", "decision")),
                "Incomplete resource check")
        require(re.fullmatch(r"R(0[1-9]|1[0-5])", r["category"]), "Invalid category")
        date.fromisoformat(r["checked"])
        require(r["decision"] in ("observe", "adopt", "skip"), "Invalid decision")
        if r["decision"] != "skip":
            require(all(r.get(k) is True for k in ("free", "allowed", "accessible")),
                    "Free access and permission for this use must be checked")
        if r["decision"] == "adopt":
            require(r.get("compatible") is True and m["evidence"], "Adoption needs fit and evidence")


def safe(path):
    require(path.resolve() == path, "Unexpected link: " + str(path))
    return path


def version(root, key, number=None):
    folder = safe(root / "records" / valid_id(key))
    if not folder.exists():
        return 0, None
    revisions = [int(p.name) for p in folder.iterdir() if re.fullmatch(r"\d{8}", p.name)]
    n = max(revisions, default=0) if number is None else number
    if not n:
        return 0, None
    require(n in revisions, "Revision does not exist")
    return n, safe(folder / f"{n:08d}")


def read(folder, key, n, full=False):
    m = json.loads(safe(folder / "metadata.json").read_text(encoding="utf-8-sig"))
    validate(m)
    require("analysis" not in m and m["schema_version"] == 1 and m["scope"] == "personal" and m["id"] == key
            and m["revision"] == n and string(m["updated"]), "Record identity mismatch")
    body = safe(folder / "analysis.md")
    require(body.is_file() and body.stat().st_size > 0, "Missing or empty analysis.md")
    if full:
        m["analysis"] = body.read_text(encoding="utf-8")
        require(hashlib.sha256(m["analysis"].encode()).hexdigest() == m["sha256"],
                "Body checksum mismatch")
    return m


@contextmanager
def locked(root):
    root.mkdir(parents=True, exist_ok=True)
    with safe(root / ".write.lock").open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        yield  # Closing the handle releases the advisory lock, including after a crash.


def scan(root):
    base = safe(root / "records")
    locations, issues = {}, []
    if base.is_dir():
        for entry in sorted(base.iterdir()):
            if entry.name.startswith("."):
                continue
            try:
                key = valid_id(entry.name)
                n, folder = version(root, key)
                require(folder, "No published revision")
                stats = [safe(folder / f).stat() for f in ("metadata.json", "analysis.md")]
                signature = json.dumps([n] + [(s.st_mtime_ns, s.st_size) for s in stats])
                locations[key] = (n, folder, signature)
            except ERRORS as err:
                issues.append(f"{entry.name}: {err}")
    return locations, issues


def summaries(locations, issues, full=False):
    for key, (n, folder, stamp) in locations.items():
        try:
            m = read(folder, key, n, full)
            m.pop("analysis", None)
            m["path"] = f"records/{key}/{folder.name}/analysis.md"
            yield key, stamp, m
        except ERRORS as err:
            issues.append(f"{key}: {err}")


def rebuild(root):
    locations, issues = scan(root)
    target = safe(root / "index.sqlite")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        new = Path(tmp) / "index.sqlite"
        with closing(sqlite3.connect(new)) as db:
            db.execute("CREATE TABLE items (id TEXT PRIMARY KEY, stamp TEXT, data TEXT)")
            for key, stamp, m in summaries(locations, issues, full=True):
                db.execute("INSERT INTO items VALUES (?,?,?)", (key, stamp, json.dumps(m, ensure_ascii=False)))
            require(not issues, "Invalid records: " + " | ".join(issues))
            require(db.execute("SELECT COUNT(*) FROM items").fetchone()[0] == len(locations),
                    "Record count mismatch")
            db.commit()
            require(db.execute("PRAGMA integrity_check").fetchone() == ("ok",), "Index verification failed")
        os.replace(new, target)
    return {"indexed": len(locations)}


def find(root, args):
    locations, issues = scan(root)
    index = safe(root / "index.sqlite")
    mode = "metadata"
    try:
        require(index.is_file(), "Index unavailable")
        with closing(sqlite3.connect(index.as_uri() + "?mode=ro", uri=True)) as db:
            rows = list(db.execute("SELECT id,stamp,data FROM items"))
        require({k: s for k, s, _ in rows} == {k: v[2] for k, v in locations.items()}, "Stale index")
        values = [json.loads(data) for _, _, data in rows]
        for m, (key, _, _) in zip(values, rows):
            validate(m)
            require(m["id"] == key and m["revision"] == locations[key][0] and
                    m["scope"] == "personal" and string(m["updated"]), "Inconsistent index")
        mode = "sqlite"
    except ERRORS:
        values = [m for _, _, m in summaries(locations, issues)]
    matches = []
    for m in values:
        if args.kind and m["kind"] != args.kind:
            continue
        if args.status:
            if args.status != "all" and args.status != m["status"]:
                continue
        elif m["status"] not in ("verified", "explicit") or m.get("resource", {}).get("decision") == "skip":
            continue
        text = json.dumps([v for k, v in m.items() if k in FIELDS], ensure_ascii=False).casefold()
        if all(word.casefold() in text for word in args.words):
            matches.append({k: m[k] for k in ("id", "kind", "status", "revision", "summary",
                    "source", "tags", "applies_if", "exceptions", "updated", "path", "resource") if k in m})
    matches.sort(key=lambda m: (m["updated"], m["id"]), reverse=True)
    return {"via": mode, "issues": issues, "total": len(matches), "items": matches[:args.limit]}


def save(root, args):
    if args.command == "save":
        raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8-sig")
        incoming = json.loads(raw)
        require(isinstance(incoming, dict), "Expected a JSON object")
        key = valid_id(incoming.get("id"))
        require(set(incoming) <= FIELDS | {"analysis"}, "Unexpected fields in input")
    else:
        key, incoming = valid_id(args.id), {"status": "archived"}
    n, folder = version(root, key)
    require(args.expect == n, f"Revision conflict: expected {args.expect}, current {n}")
    require(n or args.command == "save", "Unknown record")
    old = read(folder, key, n, True) if n else {}
    if old:
        require(incoming.get("kind", old["kind"]) == old["kind"], "Cannot change kind")
    m = {"exceptions": [], "evidence": [], "status": "candidate", **old, **incoming}
    validate(m)
    require(string(m.get("analysis")), "Missing analysis")
    if old == m:
        return {"id": key, "revision": n, "unchanged": True}
    body = m.pop("analysis").encode()
    require(n < 99999999, "Revision limit reached")
    m.update(schema_version=1, scope="personal", revision=n + 1,
             updated=datetime.now(timezone.utc).isoformat(), sha256=hashlib.sha256(body).hexdigest())
    base = safe(root / "records" / key)
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".pending-", dir=base) as tmp:
        stage = Path(tmp) / "record"
        stage.mkdir()
        (stage / "analysis.md").write_bytes(body)
        (stage / "metadata.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
        read(stage, key, n + 1, True)
        stage.rename(base / f"{n + 1:08d}")
    result = {"saved": True, "id": key, "revision": n + 1, "status": m["status"]}
    try:
        result.update(rebuild(root))
    except ERRORS as err:
        result["index_warning"] = str(err)
    return result


def main():
    home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(os.getenv("FRONTEND_UI_HOME") or home / "data" / "frontend-ui-design"))
    sub = parser.add_subparsers(required=True, dest="command")
    search = sub.add_parser("find", help="Match all terms in metadata")
    search.add_argument("words", nargs="*")
    search.add_argument("--kind", choices=KINDS)
    search.add_argument("--status", choices=STATES + ("all",))
    search.add_argument("--limit", type=int, default=8)
    get = sub.add_parser("get")
    get.add_argument("id")
    get.add_argument("--revision", type=int)
    put = sub.add_parser("save", help="Create or patch from JSON, use - for stdin")
    put.add_argument("file")
    archive = sub.add_parser("archive")
    archive.add_argument("id")
    for p in (put, archive):
        p.add_argument("--expect", type=int, required=True)
    sub.add_parser("rebuild")
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    if args.command == "find":
        require(args.limit > 0, "Limit must be positive")
        return find(root, args)
    if args.command == "get":
        n, folder = version(root, args.id, args.revision)
        require(folder, "Unknown record")
        return read(folder, args.id, n, True)
    with locked(root):
        return rebuild(root) if args.command == "rebuild" else save(root, args)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stdin, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(main(), ensure_ascii=False))
    except ERRORS as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
