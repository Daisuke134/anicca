"""Unified OSS connector registry & lazy-import adapters for Anicca's closed loop.

Connects best-in-class open-source packages across Micro/Meso/Macro/Causal/Bandit layers
without hard-coupling core CI to heavy optional dependencies:
  - Micro survey & order-effect validation: expectedparrot/edsl (MIT)
  - Meso multi-agent simulation: gdm-concordia (Apache 2.0)
  - Macro SNS diffusion simulation: camel-ai/oasis (Apache 2.0)
  - Causal uplift verification: py-why/dowhy + econml
  - Safe off-policy bandit optimization (silence/timing): st-tech/zr-obp (obp)
"""

from __future__ import annotations

import importlib.util
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class OssConnector:
    key: str
    layer: str
    repo: str
    module_name: str
    license: str
    role: str
    install_cmd: str


CONNECTORS: tuple[OssConnector, ...] = (
    OssConnector(
        key="edsl",
        layer="micro",
        repo="expectedparrot/edsl",
        module_name="edsl",
        license="MIT",
        role="Same-questionnaire AI vs real-human survey & order-effect validation",
        install_cmd="pip install edsl",
    ),
    OssConnector(
        key="concordia",
        layer="meso",
        repo="google-deepmind/concordia",
        module_name="concordia",
        license="Apache-2.0",
        role="Game-Master multi-agent interaction & coordination scenarios",
        install_cmd="pip install gdm-concordia",
    ),
    OssConnector(
        key="oasis",
        layer="macro",
        repo="camel-ai/oasis",
        module_name="oasis",
        license="Apache-2.0",
        role="Large-scale SNS diffusion & polarization simulation (up to 1M agents)",
        install_cmd="pip install camel-oasis",
    ),
    OssConnector(
        key="dowhy",
        layer="causal",
        repo="py-why/dowhy",
        module_name="dowhy",
        license="MIT",
        role="Causal effect identification, estimation & refutation on Live outcomes",
        install_cmd="pip install dowhy econml",
    ),
    OssConnector(
        key="obp",
        layer="bandit",
        repo="st-tech/zr-obp",
        module_name="obp",
        license="Apache-2.0",
        role="Off-policy evaluation (OPE) for JITAI timing & silence/restraint",
        install_cmd="pip install obp",
    ),
)


def probe_stack() -> dict[str, Any]:
    """Return availability status of every registered OSS connector without importing heavy deps."""
    items: list[dict[str, Any]] = []
    for c in CONNECTORS:
        installed = importlib.util.find_spec(c.module_name) is not None
        row = asdict(c)
        row["installed"] = installed
        items.append(row)
    return {
        "ok": True,
        "count": len(items),
        "installed_count": sum(1 for x in items if x["installed"]),
        "connectors": items,
    }


def get_connector(key: str) -> OssConnector:
    for c in CONNECTORS:
        if c.key == key:
            return c
    raise KeyError(f"Unknown OSS connector: {key}")


def build_edsl_order_effect_plan(question_text: str, options: list[str]) -> dict[str, Any]:
    """Return a deterministic EDSL-compatible forward/reverse order-effect audit plan."""
    if not options or len(options) < 2:
        raise ValueError("At least two options are required for order-effect testing")
    return {
        "connector": "edsl",
        "data_origin": "synthetic_order_effect_plan",
        "question_text": question_text,
        "arms": [
            {"arm": "forward", "options": list(options)},
            {"arm": "reversed", "options": list(reversed(options))},
        ],
    }
