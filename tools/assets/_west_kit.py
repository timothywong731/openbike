"""Shared set-up for the 1.6.3 west landmark builders (tools/assets/west_*.py; build_assets.py runs those, never this).

The builders reuse the Chelsea group's helpers (_chelsea_kit.py) as they are, as the 1.6.2 Sloane group did; this module points the
kit at lm163_west_survey.json, adds the west group's swatches, and lets a builder work in its building's own axis frame: u along
the plan's main axis (AZ degrees anticlockwise of grid east), v square to it, z metres OD, the origin at the survey site. main()
turns the mesh into the survey frame (whose +y is the survey's bearing, towards the ride) and exports it through the kit.
"""
import json
import math

import _chelsea_kit as kit
from _chelsea_kit import *  # noqa: F401,F403  (the builders take the Chelsea helpers from here)

kit.SURVEY = json.loads((kit.HERE / "lm163_west_survey.json").read_text(encoding="utf-8"))
kit.TONES |= {
    "w-white": "ece8dd",        # white render and faience
    "w-faience": "e9e0c8",      # cream glazed terracotta (Michelin House)
    "w-faience-shade": "d4c9ae",
    "w-copper": "8f6a50",       # the Design Museum's 2016 copper roof, weathered brown (lighter than #5a3b30)
    "w-copper-dark": "7a5a44",
    "w-panel": "8f9ca6",        # its grey-blue opaque wall panels
    "w-concrete": "c9c3b6",
    "w-purple-brick": "9e5a52",  # Hammersmith's red-purple brick, held lighter than #5a3b30
    "w-slate-green": "8a9488",  # a weathered green slate
    "w-tyre": "6f6b6c",         # Michelin House's tyre forms, mid grey (darker reads as glass)
    "w-tile-blue": "7f9bb8",    # its tile panels, abstract
    "w-tile-ochre": "d0a650",
    "w-niche": "c4bcae",        # the Peace Pagoda's niche backs
    "w-rag": "958a73",          # Ealing Town Hall: christ-the-saviour-ealing's rag, Bath stone and slate
    "w-bath": "d9cba8",
    "w-slate-dark": "6f7277",
}


def to_frame(p, az):
    """The survey outline in the building frame (u along az, v left of it)."""
    b, a = math.radians(p["bearing"]), math.radians(az)
    out = []
    for x, y in p["outline"]:
        de, dn = x * math.cos(b) + y * math.sin(b), -x * math.sin(b) + y * math.cos(b)
        out.append((de * math.cos(a) + dn * math.sin(a), -de * math.sin(a) + dn * math.cos(a)))
    return out


def main(name, build, az, budget=15000):
    """build(m, p, ring) works in the building frame (ring: the outline there); its vertices are turned into the survey frame."""
    def framed(m, p):
        build(m, p, to_frame(p, az))
        b, a = math.radians(p["bearing"]), math.radians(az)
        out = []
        for u, v, z in m.verts:
            de, dn = u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)
            out.append((de * math.cos(b) - dn * math.sin(b), de * math.sin(b) + dn * math.cos(b), z))
        m.verts = out
    kit.main(name, framed, budget)
