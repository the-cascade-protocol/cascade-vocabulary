"""Re-hash the rule lists after a matcher query is edited in place.

    python3 tests/rehash_rule_lists.py [--was <ref>]

A rule list row names its query by `cascade:queryPath` and the hash of the query's bytes, `cascade:queryHash`. Each row,
in every rule list version and in the copies of them under runtime/scripted-input/ and conformance/, whose hash is the
one the query had at <ref> (default origin/main) gets the hash of the query as it is now; a row with some other hash,
as the examples that give a run a hash its bytes do not have, is left as it is.
"""

import argparse
import base64
import hashlib
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROW = re.compile(r'(cascade:queryPath "(matcher/[^"]+)" ;\s*cascade:queryHash )<ni:///sha-256;([A-Za-z0-9_-]+)>')


def ni(octets):
    return base64.urlsafe_b64encode(hashlib.sha256(octets).digest()).decode("ascii").rstrip("=")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--was", default="origin/main")
    ref = parser.parse_args().was

    def row(match):
        head, path, held = match.groups()
        was = subprocess.run(["git", "show", f"{ref}:queries/{path}"], cwd=ROOT, capture_output=True)
        if was.returncode or ni(was.stdout) != held:
            return match.group(0)
        return f"{head}<ni:///sha-256;{ni((ROOT / 'queries' / path).read_bytes())}>"

    changed = []
    for folder in ("runtime", "conformance"):
        for path in sorted((ROOT / folder).rglob("*.ttl")):
            text = path.read_text(encoding="utf-8")
            new = ROW.sub(row, text)
            if new != text:
                path.write_text(new, encoding="utf-8", newline="")
                changed.append(path.relative_to(ROOT).as_posix())
    print("\n".join(changed) or "nothing to change")


main()
