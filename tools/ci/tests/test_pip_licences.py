import sys
from email.message import Message
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pip_licences as pl  # noqa: E402


def meta(expr=None, field=None, classifiers=()):
    m = Message()
    if expr:
        m["License-Expression"] = expr
    if field:
        m["License"] = field
    for c in classifiers:
        m["Classifier"] = c
    return m


def test_permissive_licences_pass_alone_and_together():
    assert pl.allowed("MIT")
    assert pl.allowed("BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0")   # numpy's bundled parts
    assert pl.allowed("Apache-2.0 OR BSD-2-Clause")
    assert pl.allowed("MPL-2.0")                                               # certifi: file-level copyleft, fine beside MIT


def test_copyleft_and_unknown_fail():
    for expr in ("GPL-3.0-only", "AGPL-3.0-or-later", "LGPL-2.1-or-later", "MIT AND GPL-2.0-only",
                 "GPL-3.0-or-later WITH GCC-exception-3.1", "LicenseRef-Proprietary", "", None):
        assert not pl.allowed(expr), expr


def test_a_choice_needs_one_allowed_term():
    assert pl.allowed("GPL-2.0-only OR MIT")
    assert not pl.allowed("(MIT OR GPL-2.0-only) AND GPL-3.0-only")


def test_the_expression_wins_then_the_classifiers_then_a_short_field():
    assert pl.licence(meta(expr="BSD-3-Clause", classifiers=["License :: OSI Approved :: MIT License"])) == "BSD-3-Clause"
    # scipy: the whole licence text (bundled runtimes included) in License, the classifier says what scipy itself is
    assert pl.licence(meta(field="Copyright (c) 2001-2002 Enthought, Inc.\nlong text", classifiers=["License :: OSI Approved :: BSD License"])) \
        == "BSD-3-Clause"
    assert pl.licence(meta(field="MIT")) == "MIT"
    assert pl.licence(meta(field="Copyright (c) someone\nAll rights reserved")) is None
    assert pl.licence(meta()) is None


def test_a_classifier_off_the_map_fails():
    gpl = pl.licence(meta(classifiers=["License :: OSI Approved :: GNU General Public License v3 (GPLv3)"]))
    assert gpl and not pl.allowed(gpl)
    assert pl.allowed(pl.licence(meta(classifiers=["License :: OSI Approved :: MIT License",
                                                   "License :: OSI Approved :: GNU General Public License v3 (GPLv3)"])))  # a dual licence
