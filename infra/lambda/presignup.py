"""Cognito pre sign-up trigger: only emails on the invite list may create an account.

Runs for Google sign-in (PreSignUp_ExternalProvider) and email sign-up
(PreSignUp_SignUp). The list is the SSM StringList named by INVITE_PARAM and is
read on every sign-up, so adding a person needs no redeploy.
"""
import os

import boto3

_ssm = None


def invited(client=None):
    global _ssm
    client = client or _ssm or boto3.client("ssm")
    _ssm = _ssm or client
    value = client.get_parameter(Name=os.environ["INVITE_PARAM"])["Parameter"]["Value"]
    return {e.strip().lower() for e in value.split(",") if e.strip()}


def handler(event, context, client=None):
    email = (event.get("request", {}).get("userAttributes", {}).get("email") or "").strip().lower()
    if not email or email not in invited(client):
        # Cognito shows this message on its sign-in page.
        raise Exception("This trip page is invite-only. Ask Ankit to add your email.")
    return event
