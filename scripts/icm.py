#!/usr/bin/env python3
"""Compatibility entry point for callers using the original ICM handoff name."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stelline


if __name__ == "__main__":
    sys.exit(stelline.cli(default_home=stelline.LEGACY_HOME))
else:
    # Older companions import icm as their Core module.
    sys.modules[__name__] = stelline
