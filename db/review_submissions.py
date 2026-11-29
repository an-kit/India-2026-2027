"""Review places suggested by friends on the trip site (OpenSpec change friend-place-submissions).

Submissions live in the DynamoDB table named by the auth stack output SubmissionsTableName.
This script uses the AWS CLI as dhaba-deployer (profile dhaba); it never prints email
addresses (none are stored) and never publishes anything by itself.

Usage (from the project root):
  db/.venv/bin/python db/review_submissions.py list
  db/.venv/bin/python db/review_submissions.py draft --accept ID [ID ...] [--reject ID ...]
      -> writes db/suggestions/friends-<date>.draft.json and marks rejected ones not_added
  db/.venv/bin/python db/review_submissions.py mark-added db/suggestions/friends-<date>.json
      -> after matching and loading: matched/verify entries become added, unmatched not_added

Then the usual path for the draft: match_places.py, review, load_suggestions.py, publish_site.py.
"""
import argparse
import datetime
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
AWS = ["--profile", "dhaba", "--region", "us-east-2"]
STACK = "dhaba-trip-auth-staging"
KIND_TO_TYPE = {"food", "cafe", "sight", "shopping", "experience"}


class CliTable:
    """The few DynamoDB calls this script needs, through the AWS CLI."""

    def __init__(self, name):
        self.name = name

    def _aws(self, *args):
        out = subprocess.run(["aws", "dynamodb", *args, "--table-name", self.name, *AWS, "--output", "json"],
                             capture_output=True, text=True)
        if out.returncode:
            sys.exit(f"aws dynamodb {args[0]} failed: {out.stderr.strip()[:300]}")
        return json.loads(out.stdout) if out.stdout.strip() else {}

    def scan(self):
        items, start = [], None
        while True:
            page = self._aws("scan", *(["--exclusive-start-key", json.dumps(start)] if start else []))
            items += [{k: next(iter(v.values())) for k, v in i.items()} for i in page.get("Items", [])]
            start = page.get("LastEvaluatedKey")
            if not start:
                return items

    def set_status(self, sub, sid, status, when):
        self._aws("update-item", "--key", json.dumps({"sub": {"S": sub}, "id": {"S": sid}}),
                  "--update-expression", "SET #st = :s, reviewedAt = :t",
                  "--expression-attribute-names", json.dumps({"#st": "status"}),
                  "--expression-attribute-values", json.dumps({":s": {"S": status}, ":t": {"N": str(when)}}))


def table_from_stack():
    out = subprocess.run(["aws", "cloudformation", "describe-stacks", "--stack-name", STACK, *AWS,
                          "--query", "Stacks[0].Outputs[?OutputKey=='SubmissionsTableName'].OutputValue", "--output", "text"],
                         capture_output=True, text=True)
    name = out.stdout.strip()
    if out.returncode:
        sys.exit(f"could not read the auth stack: {out.stderr.strip()[:300]}")
    if not name or name == "None":
        sys.exit("the auth stack has no SubmissionsTableName output; is the submissions backend deployed?")
    return CliTable(name)


def pending(items):
    return sorted((i for i in items if i.get("status") == "pending"), key=lambda i: i["id"])


def to_suggestion(i):
    """A suggestions-file entry (status draft) from a submission; our own words only."""
    kind = i.get("kind") or ""
    return {"status": "draft", "name": i["name"], "type": kind if kind in KIND_TO_TYPE else "food",
            "city": i["city"], "country": "IN", "area": i.get("area") or None, "reason": i["reason"],
            "sources": [i["link"]], "suggested_by": i.get("first_name") or "A friend",
            "submission": {"sub": i["sub"], "id": i["id"]},
            **({} if kind in KIND_TO_TYPE else {"match_note": "kind not given; check the type"})}


def make_draft(items, accept, reject):
    by_id = {i["id"]: i for i in pending(items)}
    unknown = [x for x in accept + reject if x not in by_id]
    if unknown:
        sys.exit(f"not pending (or unknown) ids: {unknown}")
    if set(accept) & set(reject):
        sys.exit("an id cannot be both accepted and rejected")
    return {"suggestions": [to_suggestion(by_id[x]) for x in accept]}, [by_id[x] for x in reject]


def outcomes(doc):
    """(sub, id, status) for each entry that came from a submission, from a reviewed suggestions file."""
    res = []
    for s in doc.get("suggestions", []):
        ref = s.get("submission")
        if ref and s.get("status") in ("matched", "verify", "unmatched"):
            res.append((ref["sub"], ref["id"], "not_added" if s["status"] == "unmatched" else "added"))
    return res


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    d = sub.add_parser("draft")
    d.add_argument("--accept", nargs="+", default=[])
    d.add_argument("--reject", nargs="*", default=[])
    m = sub.add_parser("mark-added")
    m.add_argument("json_path")
    a = ap.parse_args()
    t = table_from_stack()
    now = int(datetime.datetime.now(datetime.timezone.utc).timestamp())

    if a.cmd == "list":
        rows = pending(t.scan())
        print(f"{len(rows)} pending")
        for i in rows:
            print(f"  {i['id']}  {i.get('first_name', '?'):12} {i['city']:9} {i['name']}  |  {i['reason']}  |  {i['link']}")
        return

    if a.cmd == "draft":
        doc, rejected = make_draft(t.scan(), a.accept, a.reject)
        if doc["suggestions"]:
            out = ROOT / "db" / "suggestions" / f"friends-{datetime.date.today().isoformat()}.draft.json"
            if out.exists():
                sys.exit(f"{out} already exists; finish or rename it first")
            out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
            print(f"wrote {out.relative_to(ROOT)} with {len(doc['suggestions'])} place(s)")
        for i in rejected:
            t.set_status(i["sub"], i["id"], "not_added", now)
        print(f"marked {len(rejected)} not added")
        return

    if a.cmd == "mark-added":
        res = outcomes(json.loads(pathlib.Path(a.json_path).read_text()))
        for s, i, st in res:
            t.set_status(s, i, st, now)
        print(f"marked {sum(1 for r in res if r[2] == 'added')} added, {sum(1 for r in res if r[2] == 'not_added')} not added")


if __name__ == "__main__":
    main()
