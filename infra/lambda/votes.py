"""Votes API for the trip site (HTTP API payload 2.0, behind a Cognito JWT authorizer).

GET /votes     -> everyone's picks: [{"sub", "name", "places": [ids]}]
PUT /votes/me  -> replace the caller's own picks with {"places": [ids]}

Identity (sub, name) always comes from the validated token claims, never from
the request body, so nobody can change someone else's picks.
"""
import base64
import json
import os
import time

import boto3

MAX_PLACES = 500
_table = None


def table():
    global _table
    _table = _table or boto3.resource("dynamodb").Table(os.environ["TABLE"])
    return _table


def reply(code, body):
    return {"statusCode": code, "headers": {"content-type": "application/json"}, "body": json.dumps(body)}


def display_name(claims):
    name = claims.get("given_name") or claims.get("name") or (claims.get("email") or "").split("@")[0]
    return (name or "Someone")[:60]


def valid_places(places):
    return (isinstance(places, list) and len(places) <= MAX_PLACES
            and all(isinstance(p, int) and not isinstance(p, bool) and 0 < p < 10**9 for p in places))


def handler(event, context, tbl=None):
    t = tbl or table()
    claims = event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims", {})
    if not claims.get("sub"):
        return reply(401, {"error": "Sign in to vote."})
    route = event.get("routeKey")

    if route == "GET /votes":
        items, kwargs = [], {}
        while True:
            page = t.scan(**kwargs)
            items += page.get("Items", [])
            if "LastEvaluatedKey" not in page:
                break
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
        return reply(200, [{"sub": i["sub"], "name": i.get("name", ""), "places": [int(p) for p in i.get("places", [])]}
                           for i in items])

    if route == "PUT /votes/me":
        raw = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode("utf-8")
        try:
            places = json.loads(raw).get("places")
        except (ValueError, AttributeError):
            return reply(400, {"error": "Send JSON like {\"places\": [1, 2]}."})
        if not valid_places(places):
            return reply(400, {"error": f"places must be a list of up to {MAX_PLACES} place ids."})
        item = {"sub": claims["sub"], "name": display_name(claims), "places": sorted(set(places)),
                "updatedAt": int(time.time())}
        t.put_item(Item=item)
        return reply(200, {"places": item["places"]})

    return reply(404, {"error": "Not found."})
