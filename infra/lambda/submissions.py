"""POST /submissions, GET /submissions/me (behind the JWT authorizer).
Identity comes from the token, never the body; email is never stored."""
import base64
import json
import os
import secrets
import time

import boto3

CITIES = ("Mumbai", "Vadodara", "Jaipur", "Delhi", "Agra")
KINDS = ("food", "cafe", "sight", "shopping", "experience")
MAX_PENDING = 10
_table = None


def table():
    global _table
    _table = _table or boto3.resource("dynamodb").Table(os.environ["TABLE"])
    return _table


def reply(code, body):
    return {"statusCode": code, "headers": {"content-type": "application/json"}, "body": json.dumps(body)}


def first_name(c):
    n = c.get("given_name") or (c.get("name") or "").split(" ")[0] or (c.get("email") or "").split("@")[0]
    return (n or "A friend")[:40]


def mine(t, sub):
    items, kw = [], {"FilterExpression": "#s = :s", "ExpressionAttributeNames": {"#s": "sub"},
                     "ExpressionAttributeValues": {":s": sub}}
    while True:
        page = t.scan(**kw)
        items += page.get("Items", [])
        if "LastEvaluatedKey" not in page:
            return items
        kw["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def text(d, k, top):
    v = d.get(k)
    v = v.strip() if isinstance(v, str) else ""
    return v if len(v) <= top else None


def check(d):
    city, name, reason = text(d, "city", 40), text(d, "name", 200), text(d, "reason", 200)
    link, kind, area = text(d, "link", 500), text(d, "kind", 20), text(d, "area", 80)
    if city not in CITIES:
        return None, "Pick one of the trip cities: " + ", ".join(CITIES) + "."
    if not name:
        return None, "Add the place name (up to 200 characters)."
    if not reason:
        return None, "Say what's good there (up to 200 characters)."
    if not link or not link.startswith("https://") or any(ch.isspace() for ch in link):
        return None, "Add a link starting with https:// (up to 500 characters)."
    if kind is None or (kind and kind not in KINDS):
        return None, "Kind must be one of: " + ", ".join(KINDS) + "."
    if area is None:
        return None, "Keep the area under 80 characters."
    return {"city": city, "name": name, "reason": reason, "link": link, "kind": kind, "area": area}, None


def handler(event, context, tbl=None):
    t = tbl or table()
    c = event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims", {})
    if not c.get("sub"):
        return reply(401, {"error": "Sign in to add a place."})
    route = event.get("routeKey")

    if route == "GET /submissions/me":
        out = sorted(mine(t, c["sub"]), key=lambda i: i["id"], reverse=True)
        return reply(200, [{k: (int(i[k]) if k == "submittedAt" else i.get(k, "")) for k in
                            ("id", "name", "city", "kind", "area", "reason", "link", "status", "submittedAt")} for i in out])

    if route == "POST /submissions":
        raw = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode("utf-8")
        try:
            d = json.loads(raw)
            assert isinstance(d, dict)
        except (ValueError, AssertionError):
            return reply(400, {"error": "Send the place as JSON."})
        fields, err = check(d)
        if err:
            return reply(400, {"error": err})
        if sum(1 for i in mine(t, c["sub"]) if i.get("status") == "pending") >= MAX_PENDING:
            return reply(429, {"error": "You have 10 suggestions waiting for review. Ankit will get to them soon!"})
        now = time.time()
        item = {"sub": c["sub"], "id": f"{int(now * 1000):013d}-{secrets.token_hex(2)}", **fields,
                "first_name": first_name(c), "status": "pending", "submittedAt": int(now)}
        t.put_item(Item=item)
        return reply(201, {"id": item["id"], "status": "pending"})

    return reply(404, {"error": "Not found."})
