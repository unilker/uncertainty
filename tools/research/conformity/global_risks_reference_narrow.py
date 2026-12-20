#!/usr/bin/env python3
"""Narrow gamma prior (mean 100, sd 0.01): both routes on the range mean +- 45 sd (the mass outside is below 1e-300).

Usage (from this directory): python3 global_risks_reference_narrow.py > reference_narrow.json
"""
import json
import sys

from global_risks_reference import both, prior

gn = prior("gamma", mean=100.0, sd=0.01)
gn["lo"], gn["hi"] = 100.0 - 0.45, 100.0 + 0.45
json.dump({"gamma_narrow_prior": both(gn, None, 100.02, None, 100.02, 0.005)}, sys.stdout, indent=1)
print()
