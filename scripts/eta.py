#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
eta.py — Compute local return time from a countdown string (HH:MM:SS).

Usage:
  python eta.py --countdown "00:59:33"

Output JSON:
  {"seconds_remaining": 3573, "computed_at": "2026-12-25 10:16:47", "eta_local": "2026-12-25 11:16", "eta_hm": "11:16"}
"""

import argparse
import json
import sys
from datetime import datetime, timedelta


def main() -> None:
    p = argparse.ArgumentParser(description="Convert HH:MM:SS countdown to local ETA")
    p.add_argument("--countdown", required=True, help="Countdown string like HH:MM:SS or MM:SS")
    args = p.parse_args()

    parts = args.countdown.strip().split(":")
    if len(parts) not in (2, 3):
        raise SystemExit("Invalid countdown format, expected HH:MM:SS or MM:SS")
    try:
        nums = [int(x) for x in parts]
    except ValueError:
        raise SystemExit("Countdown parts must be integers")

    seconds = nums[0] * 3600 + nums[1] * 60 + nums[2] if len(nums) == 3 else nums[0] * 60 + nums[1]
    now = datetime.now()
    eta = now + timedelta(seconds=seconds)
    json.dump(
        {
            "seconds_remaining": seconds,
            "computed_at": now.strftime("%Y-%m-%d %H:%M:%S"),
            "eta_local": eta.strftime("%Y-%m-%d %H:%M"),
            "eta_hm": eta.strftime("%H:%M"),
        },
        sys.stdout,
        ensure_ascii=False,
        indent=2,
    )
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
