"""
Dynamic Strategy Auto-Discovery Loader.
Scans `strategies/` (including subfolders), automatically imports every valid
concrete `BaseStrategy` subclass, and registers it by `strategy_id`.
"""

from __future__ import annotations

import importlib
import inspect
from pathlib import Path
from typing import Any

from strategies.base_strategy import BaseStrategy


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_STRATEGIES_DIR = BASE_DIR / "strategies"


def discover_strategies(
    strategies_dir: Path = DEFAULT_STRATEGIES_DIR,
) -> dict[str, BaseStrategy]:
    """
    Scan `strategies_dir` recursively for concrete `BaseStrategy` subclasses.
    Files or directories starting with `_` (e.g. `_example_template.py`) and
    `base_strategy.py` are skipped automatically.
    """
    registry: dict[str, BaseStrategy] = {}
    if not strategies_dir.exists():
        return registry

    for py_file in sorted(strategies_dir.rglob("*.py")):
        rel_parts = py_file.relative_to(BASE_DIR).parts
        if any(part.startswith("_") for part in rel_parts):
            continue
        if py_file.name == "base_strategy.py":
            continue

        module_name = ".".join(py_file.relative_to(BASE_DIR).with_suffix("").parts)
        module = importlib.import_module(module_name)

        for _, obj in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(obj, BaseStrategy)
                and obj is not BaseStrategy
                and not inspect.isabstract(obj)
                and obj.__module__ == module.__name__
            ):
                instance = obj()
                if not instance.strategy_id:
                    raise ValueError(
                        f"Strategy class {obj.__name__} in {module_name} must define a non-empty `strategy_id`."
                    )
                registry[instance.strategy_id] = instance

    return registry


def list_strategies_metadata(
    strategies_dir: Path = DEFAULT_STRATEGIES_DIR,
) -> list[dict[str, Any]]:
    """Return serialized metadata for all discovered strategies."""
    return [s.to_metadata() for s in discover_strategies(strategies_dir).values()]


def get_strategy(
    strategy_id: str,
    strategies_dir: Path = DEFAULT_STRATEGIES_DIR,
) -> BaseStrategy:
    """Lookup a single discovered strategy by ID."""
    reg = discover_strategies(strategies_dir)
    if strategy_id not in reg:
        raise KeyError(
            f"Unknown strategy_id '{strategy_id}'. Available: {list(reg.keys())}"
        )
    return reg[strategy_id]
