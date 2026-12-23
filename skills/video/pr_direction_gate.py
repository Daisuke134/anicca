#!/usr/bin/env python3
"""Deterministic PR Video Anti-AI Direction Gate for Anicca.

Enforces RULE PR-VIDEO-ANTI-AI-DIRECTION (kua's verified public methodology,
https://note.com/kuuuuuuua/n/naa8639e22c91) paired with RULE NO-MOCK-REAL-UI-ONLY:
  1. Real UI capture only (capture_source == "real_ui")
  2. Input-first swipe reference (non-empty reference_id)
  3. Angle variety (>= 2 distinct camera angles across scenes)
  4. Continuous micro-motion (zero scenes with micro_motion == "none"; stagnant beat <= 4.0s)
  5. Seamless visual continuity (Tip 01: zero consecutive hard_cut transitions;
     seamless transitions must name a concrete carried_element)
  6. Tactile micro-details (>= 1 scene with tactile_detail specified)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

VALID_ANGLES = {"front", "angled", "closeup", "wide", "over_shoulder", "top_down"}
SEAMLESS_TRANSITIONS = {
    "seamless_bridge",
    "element_morph",
    "camera_push",
    "slide_reveal",
    "word_flight",
    "pill_morph",
}
MAX_BEAT_DURATION_S = 4.0


def validate_pr_direction_spec(spec: dict[str, Any]) -> list[str]:
    """Return a list of violation strings (empty list means PASS)."""
    errors: list[str] = []

    if not isinstance(spec, dict):
        return ["spec must be a JSON object"]

    if not str(spec.get("reference_id") or "").strip():
        errors.append("missing reference_id (Input-First Swipe Library rule)")

    scenes = spec.get("scenes")
    if not isinstance(scenes, list) or len(scenes) < 2:
        errors.append("scenes must contain at least 2 beats")
        return errors

    angles: set[str] = set()
    tactile_count = 0
    consecutive_hard_cuts = 0

    for idx, scene in enumerate(scenes):
        sid = scene.get("id", f"scene_{idx}")
        if scene.get("capture_source") != "real_ui":
            errors.append(f"{sid}: capture_source must be 'real_ui' (RULE NO-MOCK-REAL-UI-ONLY)")

        angle = str(scene.get("camera_angle") or "").strip()
        if angle not in VALID_ANGLES:
            errors.append(f"{sid}: invalid camera_angle '{angle}' (allowed: {sorted(VALID_ANGLES)})")
        else:
            angles.add(angle)

        micro_motion = str(scene.get("micro_motion") or "").strip().lower()
        if not micro_motion or micro_motion == "none":
            errors.append(f"{sid}: micro_motion must be non-empty and not 'none' (Continuous Micro-Motion pillar)")

        dur = scene.get("duration_s")
        if not isinstance(dur, (int, float)) or dur <= 0:
            errors.append(f"{sid}: duration_s must be a positive number")
        elif dur > MAX_BEAT_DURATION_S:
            errors.append(f"{sid}: duration_s={dur} exceeds {MAX_BEAT_DURATION_S}s max per beat")

        if str(scene.get("tactile_detail") or "").strip():
            tactile_count += 1

        if idx > 0:
            trans = str(scene.get("transition_in") or "").strip()
            if trans == "hard_cut":
                consecutive_hard_cuts += 1
                if consecutive_hard_cuts >= 2:
                    errors.append(f"{sid}: consecutive hard_cut forbidden (Tip 01 Seamless Continuity)")
            elif trans in SEAMLESS_TRANSITIONS:
                consecutive_hard_cuts = 0
                if not str(scene.get("carried_element") or "").strip():
                    errors.append(f"{sid}: seamless transition '{trans}' requires carried_element")
            else:
                errors.append(
                    f"{sid}: invalid transition_in '{trans}' "
                    f"(use one of {sorted(SEAMLESS_TRANSITIONS)} or single hard_cut)"
                )

    if len(angles) < 2:
        errors.append(f"camera angle variety too low ({len(angles)} < 2 distinct angles)")

    if tactile_count < 1:
        errors.append("at least 1 scene must specify tactile_detail (Tactile Micro-Details pillar)")

    return errors


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 1:
        print("usage: pr_direction_gate.py <storyboard_spec.json>", file=sys.stderr)
        return 2
    path = Path(args[0])
    spec = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_pr_direction_spec(spec)
    if errors:
        print(f"FAIL ({len(errors)} violations) for {path}:")
        for err in errors:
            print(f"  - {err}")
        return 1
    print(f"PASS: {path} satisfies RULE PR-VIDEO-ANTI-AI-DIRECTION + NO-MOCK-REAL-UI-ONLY ({len(spec['scenes'])} scenes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
