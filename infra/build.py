"""Build infra/build/trip-auth.yaml from infra/trip-auth.src.yaml by inlining the tested Lambda code.

Usage (from the project root): python3 -I infra/build.py
The Lambda files in infra/lambda are the source of truth; never edit the built file.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
PARTS = {"__PRESIGNUP_CODE__": "presignup.py", "__VOTES_CODE__": "votes.py",
         "__SUBMISSIONS_CODE__": "submissions.py"}
LIMIT = 4096  # CloudFormation ZipFile limit in bytes


def main():
    text = (ROOT / "trip-auth.src.yaml").read_text()
    lines = []
    for line in text.splitlines():
        marker = line.strip()
        if marker in PARTS:
            code = (ROOT / "lambda" / PARTS[marker]).read_text()
            if len(code.encode()) > LIMIT:
                raise SystemExit(f"{PARTS[marker]} is over the {LIMIT}-byte inline limit")
            indent = line[: len(line) - len(line.lstrip())]
            lines += [(indent + c) if c.strip() else "" for c in code.splitlines()]
        else:
            lines.append(line)
    out = ROOT / "build" / "trip-auth.yaml"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out.relative_to(ROOT.parent)} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
