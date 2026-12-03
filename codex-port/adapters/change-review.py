#!/usr/bin/env python3
"""Use the upstream branch review interlock on both plugin layouts."""

import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".claude/hooks/require-change-review.py"
spec = importlib.util.spec_from_file_location("tsh_change_review", SOURCE)
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)
review.REVIEWED_PATHS += ("codex-port/", ".agents/", ".codex/")
sys.exit(review.main())
