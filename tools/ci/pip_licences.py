"""Licence gate for the Python tools' dependencies (CI, python job). Every installed distribution needs a licence on the allowlist, one
that sits beside OpenBike's MIT code without conditions on it: GPL, AGPL, LGPL and anything unknown fail. The tools don't ship in the
MSI (.github/check-licences.ps1 gates what does), so this keeps the repo's own build chain clear of copyleft.
Run it with the Python whose packages it checks, after the pip install: python tools/ci/pip_licences.py"""
import importlib.metadata as md
import os
import re
import sys

ALLOWED = {"MIT", "MIT-0", "BSD-2-Clause", "BSD-3-Clause", "0BSD", "Apache-2.0", "ISC", "Zlib", "CC0-1.0", "Unlicense", "BSL-1.0",
           "PSF-2.0", "Python-2.0", "MPL-2.0"}
# Trove classifiers, for packages that predate License-Expression. One off this map fails until it is added here.
CLASSIFIERS = {"MIT License": "MIT", "BSD License": "BSD-3-Clause", "Apache Software License": "Apache-2.0", "ISC License (ISCL)": "ISC",
               "Mozilla Public License 2.0 (MPL 2.0)": "MPL-2.0", "Python Software Foundation License": "PSF-2.0",
               "The Unlicense (Unlicense)": "Unlicense", "zlib/libpng License": "Zlib"}


def licence(meta):
    """The SPDX expression a distribution declares: its License-Expression, else its licence classifiers (several are a choice), else
    a one-line License field. None when it declares nothing usable."""
    if expr := meta.get("License-Expression"):
        return expr.strip()
    names = [c.split(" :: ")[-1] for c in meta.get_all("Classifier") or [] if c.startswith("License :: ")]
    if names:
        return " OR ".join(CLASSIFIERS.get(n, "LicenseRef-" + re.sub(r"\W+", "-", n)) for n in names)
    field = (meta.get("License") or "").strip()
    return field if field and "\n" not in field and len(field) < 60 else None


def allowed(expr):
    """'A AND B' needs every term allowed, anything else (one term, 'A OR B') needs one; WITH's exception counts as a term.
    ponytail: nested mixed AND/OR is read as AND, which can only fail a licence that would pass, never the reverse."""
    terms = [t for t in re.split(r"\s+(?:AND|OR|WITH)\s+|[()\s]+", expr or "") if t]
    if not terms:
        return False
    return all(t in ALLOWED for t in terms) if re.search(r"\sAND\s", expr) else any(t in ALLOWED for t in terms)


def main():
    rows, bad = [], 0
    for d in sorted(md.distributions(), key=lambda d: d.metadata["Name"].lower()):
        expr = licence(d.metadata)
        ok = allowed(expr)
        bad += not ok
        rows.append((ok, d.metadata["Name"], d.version, expr or "no licence declared"))
        print(f"{'ok' if ok else 'FAIL':5} {d.metadata['Name']:28} {d.version:14} {expr or 'no licence declared'}")
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as f:
            f.write("### Python tool licences\n| | Package | Version | Licence |\n|---|---|---|---|\n")
            f.writelines(f"| {'ok' if ok else 'FAIL'} | {n} | {v} | {e} |\n" for ok, n, v, e in rows)
    if bad:
        sys.exit(f"{bad} package(s) outside the allowlist: {', '.join(sorted(ALLOWED))}")


if __name__ == "__main__":
    main()
