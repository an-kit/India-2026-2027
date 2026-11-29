"""Unit tests for the trip-site Lambdas, with fake SSM and DynamoDB (no AWS calls).

Run from the project root: python3 -I infra/lambda/test_lambdas.py
"""
import json
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.modules.setdefault("boto3", types.SimpleNamespace(client=None, resource=None))  # never used: fakes are passed in
os.environ.setdefault("INVITE_PARAM", "/dhaba/trip/test/invite-list")
os.environ.setdefault("TABLE", "dhaba-test-votes")

import presignup  # noqa: E402
import votes  # noqa: E402


class FakeSSM:
    def __init__(self, value):
        self.value = value

    def get_parameter(self, Name):
        return {"Parameter": {"Value": self.value}}


class FakeTable:
    def __init__(self):
        self.items = {}

    def put_item(self, Item):
        self.items[Item["sub"]] = Item

    def scan(self, **kwargs):
        return {"Items": list(self.items.values())}


def signup(email, source="PreSignUp_ExternalProvider"):
    return {"triggerSource": source, "request": {"userAttributes": {"email": email}}, "response": {}}


def call(route, sub="u1", body=None, **claims):
    claims = {"sub": sub, **claims} if sub else claims
    return {"routeKey": route, "body": json.dumps(body) if body is not None else None,
            "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}


def fresh_ssm(value):
    presignup._ssm = None  # the module caches its client; reset between tests
    return FakeSSM(value)


def test_unknown_email_refused():
    try:
        presignup.handler(signup("stranger@example.com"), None, fresh_ssm("ankit@example.com,priya@example.com"))
    except Exception as e:
        assert "invite-only" in str(e)
    else:
        raise AssertionError("an email not on the list must be refused")


def test_invited_email_allowed_case_insensitive():
    ev = signup(" Priya@Example.com ", "PreSignUp_SignUp")
    assert presignup.handler(ev, None, fresh_ssm("ankit@example.com, priya@example.com")) is ev


def test_missing_email_refused():
    try:
        presignup.handler({"request": {"userAttributes": {}}}, None, fresh_ssm("a@b.c"))
    except Exception:
        return
    raise AssertionError("no email must be refused")


def test_put_uses_token_identity_not_body():
    t = FakeTable()
    r = votes.handler(call("PUT /votes/me", sub="real-sub", body={"places": [3, 1, 3], "sub": "someone-else"},
                           given_name="Priya"), None, t)
    assert r["statusCode"] == 200
    assert list(t.items) == ["real-sub"] and t.items["real-sub"]["places"] == [1, 3]
    assert t.items["real-sub"]["name"] == "Priya"


def test_invalid_places_rejected():
    t = FakeTable()
    for bad in ([1, "x"], [0], [True], "1,2", list(range(1, 502)), [-5]):
        r = votes.handler(call("PUT /votes/me", body={"places": bad}), None, t)
        assert r["statusCode"] == 400, bad
    assert not t.items


def test_not_signed_in_rejected():
    r = votes.handler(call("PUT /votes/me", sub=None, body={"places": [1]}), None, FakeTable())
    assert r["statusCode"] == 401


def test_get_returns_everyone():
    t = FakeTable()
    votes.handler(call("PUT /votes/me", sub="a", body={"places": [1]}, name="Ankit Patel"), None, t)
    votes.handler(call("PUT /votes/me", sub="b", body={"places": [1, 2]}, email="priya@example.com"), None, t)
    out = json.loads(votes.handler(call("GET /votes", sub="a"), None, t)["body"])
    assert {o["sub"]: (o["name"], o["places"]) for o in out} == {"a": ("Ankit Patel", [1]), "b": ("priya", [1, 2])}


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for f in fns:
        f()
        print("PASS", f.__name__)
    print(f"{len(fns)} tests passed")
