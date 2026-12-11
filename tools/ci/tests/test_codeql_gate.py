import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import codeql_gate as gate  # noqa: E402


def result(rule, line, suppressed=False):
    r = {"ruleId": rule, "message": {"text": f"{rule} here"},
         "locations": [{"physicalLocation": {"artifactLocation": {"uri": "src/A.cs"}, "region": {"startLine": line}}}]}
    if suppressed:
        r["suppressions"] = [{"kind": "inSource"}]
    return r


SARIF = {"runs": [{
    "tool": {"driver": {"name": "CodeQL", "rules": []}, "extensions": [{"name": "codeql/csharp-queries", "rules": [
        {"id": "cs/path-injection", "properties": {"problem.severity": "error", "security-severity": "7.5"}},
        {"id": "cs/weak-crypto", "properties": {"problem.severity": "recommendation", "security-severity": "5.0"}},
        {"id": "cs/useless-assignment-to-local", "properties": {"problem.severity": "warning"}},
        {"id": "cs/linq/missed-where", "properties": {"problem.severity": "recommendation"}},
    ]}]},
    "results": [result("cs/path-injection", 3), result("cs/weak-crypto", 4), result("cs/useless-assignment-to-local", 5),
                result("cs/linq/missed-where", 6), result("cs/useless-assignment-to-local", 7, suppressed=True)],
}]}


def test_security_findings_and_quality_warnings_fail_recommendations_do_not():
    fatal = {(f.rule, f.where) for f in gate.findings(SARIF) if f.fatal}
    assert fatal == {("cs/path-injection", "src/A.cs:3"), ("cs/weak-crypto", "src/A.cs:4"),
                     ("cs/useless-assignment-to-local", "src/A.cs:5")}


def test_a_suppressed_finding_is_left_out():
    assert "src/A.cs:7" not in {f.where for f in gate.findings(SARIF)}


def test_a_clean_run_passes():
    assert gate.findings({"runs": [{"tool": {"driver": {"name": "CodeQL"}}, "results": []}]}) == []
