#!/usr/bin/env python3
"""Deprecated shim. Use orb_sentinel_shell.py instead."""
import sys

from orb_sentinel_shell import OrbSentinelShell, _main  # noqa: F401

CALIFloatingOrb = OrbSentinelShell

if __name__ == "__main__":
    print("floating_assistant_orb.py is deprecated. Use orb_sentinel_shell.py.", file=sys.stderr)
    _main()
