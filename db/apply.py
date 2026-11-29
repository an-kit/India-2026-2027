"""Run SQL files against the dhaba Aurora cluster using IAM auth.

Each file runs in its own transaction. A short-lived IAM token is generated
with the AWS CLI for every run; it is never printed or written to disk.

Usage:
  python db/apply.py --check                         # read-only: SELECT version()
  python db/apply.py db/dhaba_schema.sql db/seed_columbus_chicago.sql
  python db/apply.py --schema tmp_check --create-schema --drop-schema FILE...
  python db/apply.py --rollback db/checks.sql        # run, then roll back

Defaults target staging; override with --host / --profile / --region / --user.
"""
import argparse
import re
import ssl
import subprocess
import sys

import pg8000.native

STAGING_HOST = "dhaba-staging.cluster-cd6so2c2cd61.us-east-2.rds.amazonaws.com"


def iam_token(host=STAGING_HOST, user="postgres", region="us-east-2", profile="dhaba"):
    """15-minute IAM auth token from the AWS CLI. Never print or store it."""
    return subprocess.check_output(
        ["aws", "rds", "generate-db-auth-token", "--hostname", host, "--port", "5432",
         "--username", user, "--region", region, "--profile", profile],
        text=True,
    ).strip()


def connect(a):
    # A paused Serverless v2 cluster takes a few seconds to resume; allow for it.
    return pg8000.native.Connection(
        a.user, host=a.host, port=5432, database=a.database,
        password=iam_token(a.host, a.user, a.region, a.profile),
        ssl_context=ssl.create_default_context(), timeout=120,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--check", action="store_true", help="read-only connectivity check")
    ap.add_argument("--rollback", action="store_true", help="roll back each file after running")
    ap.add_argument("--schema", help="run with search_path set to this schema")
    ap.add_argument("--create-schema", action="store_true")
    ap.add_argument("--drop-schema", action="store_true", help="drop --schema at the end")
    ap.add_argument("--host", default=STAGING_HOST)
    ap.add_argument("--database", default="postgres")
    ap.add_argument("--user", default="postgres")
    ap.add_argument("--profile", default="dhaba")
    ap.add_argument("--region", default="us-east-2")
    a = ap.parse_args()

    if a.schema and not re.fullmatch(r"[a-z_][a-z0-9_]*", a.schema):
        sys.exit("--schema must be a lowercase identifier")
    if not a.check and not a.files:
        ap.error("give SQL files or --check")

    conn = connect(a)
    try:
        if a.check:
            print(conn.run("SELECT version(), current_user")[0])
            return
        if a.schema:
            if a.create_schema:
                conn.run(f"CREATE SCHEMA {a.schema}")
            conn.run(f"SET search_path TO {a.schema}")
        for path in a.files:
            with open(path, encoding="utf-8") as f:
                sql = f.read()
            conn.run("BEGIN")
            try:
                conn.execute_simple(sql)
            except Exception:
                conn.run("ROLLBACK")
                print(f"FAILED (rolled back): {path}")
                raise
            conn.run("ROLLBACK" if a.rollback else "COMMIT")
            print(f"{'ran and rolled back' if a.rollback else 'applied'}: {path}")
            for notice in conn.notices:
                print("  ", notice.get(b"M", b"").decode())
            conn.notices.clear()
    finally:
        if a.schema and a.drop_schema:
            conn.run("SET search_path TO public")
            conn.run(f"DROP SCHEMA {a.schema} CASCADE")
            print(f"dropped schema {a.schema}")
        conn.close()


if __name__ == "__main__":
    main()
