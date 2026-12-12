import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import codeql_gate as gate  # noqa: E402


def result(rule, line, file="src/A.cs", suppressed=False):
    r = {"ruleId": rule, "message": {"text": f"{rule} here"},
         "locations": [{"physicalLocation": {"artifactLocation": {"uri": file}, "region": {"startLine": line}}}]}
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
                result("cs/useless-assignment-to-local", 6), result("cs/linq/missed-where", 7),
                result("cs/useless-assignment-to-local", 8, suppressed=True)],
}]}


def failing(allow):
    return {(f.rule, f.line) for f in gate.failing(gate.findings(SARIF), allow)}


def test_security_findings_always_fail_recommendations_never():
    assert failing({"cs/useless-assignment-to-local": {"src/A.cs": 2}, "cs/path-injection": {"src/A.cs": 9}}) == \
        {("cs/path-injection", 3), ("cs/weak-crypto", 4)}


def test_a_reviewed_security_finding_passes_one_more_in_its_file_fails():
    why = {"cs/path-injection": {"src/A.cs": {"count": 1, "why": "the path is a constant"}}}
    assert ("cs/path-injection", 3) not in {(f.rule, f.line) for f in gate.failing(gate.findings(SARIF), {}, why)}
    why["cs/path-injection"]["src/A.cs"]["count"] = 0
    assert ("cs/path-injection", 3) in {(f.rule, f.line) for f in gate.failing(gate.findings(SARIF), {}, why)}


def test_quality_warnings_fail_beyond_their_files_allowance():
    assert ("cs/useless-assignment-to-local", 5) in failing({"cs/useless-assignment-to-local": {"src/A.cs": 1}})
    assert ("cs/useless-assignment-to-local", 5) in failing({"cs/useless-assignment-to-local": {"src/B.cs": 2}})  # another file's
    assert ("cs/useless-assignment-to-local", 5) not in failing({"cs/useless-assignment-to-local": {"src/A.cs": 2}})


def test_a_suppressed_finding_is_left_out():
    assert 8 not in {f.line for f in gate.findings(SARIF)}


def test_update_records_quality_counts_for_the_languages_it_saw():
    old = {"cs/useless-assignment-to-local": {"src/Gone.cs": 4}, "py/unused-local-variable": {"tools/a.py": 1}}
    assert gate.updated(old, gate.findings(SARIF), {"cs"}) == \
        {"cs/useless-assignment-to-local": {"src/A.cs": 2}, "py/unused-local-variable": {"tools/a.py": 1}}


def test_a_clean_run_passes():
    assert gate.failing(gate.findings({"runs": [{"tool": {"driver": {"name": "CodeQL"}}, "results": []}]}), {}) == []
