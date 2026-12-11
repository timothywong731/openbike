"""CodeQL gate (.github/workflows/codeql.yml). The repo is private, so code scanning can't hold the alerts: this step is what makes
them fail the build. On the SARIF the analyze step wrote:
- a security finding (its query carries a security-severity) fails unless a person has read it and recorded why it is safe under
  "reviewed" in codeql_allowlist.json (rule -> file -> {count, why}); --update-allowlist never writes that section;
- a quality finding at error or warning severity fails when its file has more of that rule than codeql_allowlist.json allows: the
  counts CodeQL found when the gate came in (0.18.0). A new file is allowed none. Lower a count when you fix one; never raise one to
  let a new finding through;
- recommendations are listed and never fail; a finding suppressed in the source is left out.
  python tools/ci/codeql_gate.py sarif/*.sarif
  python tools/ci/codeql_gate.py --update-allowlist sarif/*.sarif   (the SARIF from a run: gh run download <id> -D sarif)"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

ALLOWLIST = Path(__file__).with_name("codeql_allowlist.json")


class Finding(NamedTuple):
    rule: str
    severity: str        # CodeQL's problem.severity: error, warning or recommendation
    security: bool
    file: str
    line: int
    message: str


def findings(sarif):
    out = []
    for run in sarif["runs"]:
        tool = run["tool"]
        rules = {r["id"]: r.get("properties", {}) for c in [tool["driver"], *tool.get("extensions", [])] for r in c.get("rules", [])}
        for res in run.get("results", []):
            if res.get("suppressions"):
                continue
            props = rules.get(res["ruleId"], {})
            loc = (res.get("locations") or [{}])[0].get("physicalLocation", {})
            out.append(Finding(res["ruleId"], props.get("problem.severity", res.get("level", "warning")), "security-severity" in props,
                               loc.get("artifactLocation", {}).get("uri", "?"), loc.get("region", {}).get("startLine", 0),
                               res["message"]["text"]))
    return out


def counted(found):
    """What the allowlist counts: quality findings at error or warning severity, per rule and file."""
    return Counter((f.rule, f.file) for f in found if not f.security and f.severity in ("error", "warning"))


def failing(found, allow, reviewed=None):
    """Every finding of a rule in a file that has more of them than allowed: quality ones by the allowlist's counts, security ones
    by what has been reviewed (none unless recorded)."""
    reviewed = reviewed or {}
    over = {k for k, n in counted(found).items() if n > allow.get(k[0], {}).get(k[1], 0)}
    security = Counter((f.rule, f.file) for f in found if f.security)
    over |= {k for k, n in security.items() if n > reviewed.get(k[0], {}).get(k[1], {}).get("count", 0)}
    return [f for f in found if (f.rule, f.file) in over]


def updated(allow, found, prefixes):
    """The allowlist with the counts of these findings, for the languages (rule prefixes) the SARIF covered."""
    keep = {(r, f): n for r, files in allow.items() for f, n in files.items() if r.split("/")[0] not in prefixes}
    out = {}
    for (rule, file), n in sorted({**keep, **counted(found)}.items()):
        out.setdefault(rule, {})[file] = n
    return out


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--update-allowlist", action="store_true")
    p.add_argument("sarif", nargs="+")
    a = p.parse_args(argv)
    sarifs = [json.loads(Path(s).read_text(encoding="utf-8")) for s in a.sarif]
    found = [f for s in sarifs for f in findings(s)]
    doc = json.loads(ALLOWLIST.read_text(encoding="utf-8")) if ALLOWLIST.exists() else {"findings": {}}
    if a.update_allowlist:
        prefixes = {r["id"].split("/")[0] for s in sarifs for run in s["runs"]
                    for c in [run["tool"]["driver"], *run["tool"].get("extensions", [])] for r in c.get("rules", [])}
        doc["findings"] = updated(doc["findings"], found, prefixes)
        ALLOWLIST.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    bad = failing(found, doc["findings"], doc.get("reviewed"))
    for f in sorted(bad, key=lambda f: (f.rule, f.file, f.line)):
        print(f"FAIL {f.rule} ({'security' if f.security else f.severity}) {f.file}:{f.line}: {f.message.splitlines()[0][:160]}")
    for (rule, file), n in sorted(counted(found).items()):
        if n < doc["findings"].get(rule, {}).get(file, 0):
            print(f"lower codeql_allowlist.json: {rule} {file} {doc['findings'][rule][file]} -> {n}")
    print(f"{len(found)} finding(s): {sum(f.security for f in found)} security, {sum(counted(found).values())} quality warnings "
          f"(allowlist: {sum(n for files in doc['findings'].values() for n in files.values())}), {len(bad)} failing the gate")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
