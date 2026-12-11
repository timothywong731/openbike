"""CodeQL gate (.github/workflows/codeql.yml). Fails on any finding of a security query (it carries a security-severity) and on a
quality finding at error or warning severity; recommendations are listed and never fail. A finding suppressed in the source is left out.
The repo is private, so code scanning can't hold the alerts: this step is what makes them fail the build.
Run it on the SARIF CodeQL's analyze step wrote: python tools/ci/codeql_gate.py sarif/*.sarif"""
import json
import sys
from pathlib import Path
from typing import NamedTuple


class Finding(NamedTuple):
    fatal: bool
    rule: str
    severity: str
    where: str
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
            severity = props.get("problem.severity", res.get("level", "warning"))
            loc = (res.get("locations") or [{}])[0].get("physicalLocation", {})
            out.append(Finding("security-severity" in props or severity in ("error", "warning"), res["ruleId"],
                               f"security {props['security-severity']}" if "security-severity" in props else severity,
                               f"{loc.get('artifactLocation', {}).get('uri', '?')}:{loc.get('region', {}).get('startLine', 0)}",
                               res["message"]["text"]))
    return out


def main(paths):
    found = [f for p in paths for f in findings(json.loads(Path(p).read_text(encoding="utf-8")))]
    for f in sorted(found, key=lambda f: (not f.fatal, f.rule, f.where)):
        print(f"{'FAIL' if f.fatal else 'note':5} {f.rule:45} {f.severity:14} {f.where}: {f.message.splitlines()[0][:160]}")
    fatal = sum(f.fatal for f in found)
    print(f"{len(found)} finding(s), {fatal} failing the gate")
    if fatal:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
