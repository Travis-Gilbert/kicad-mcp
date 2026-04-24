from __future__ import annotations

from pathlib import Path

import sexpdata


def load(path: str | Path):
    return sexpdata.loads(Path(path).read_text())


def find_all(tree, key: str) -> list:
    """Depth-first collect all subtrees whose head Symbol matches key."""
    results = []

    def walk(node):
        if (
            isinstance(node, list)
            and node
            and isinstance(node[0], sexpdata.Symbol)
            and node[0].value() == key
        ):
            results.append(node)
        if isinstance(node, list):
            for child in node:
                walk(child)

    walk(tree)
    return results


def get_value(node, key: str, default=None):
    for child in node[1:]:
        if (
            isinstance(child, list)
            and child
            and isinstance(child[0], sexpdata.Symbol)
            and child[0].value() == key
        ):
            return child[1] if len(child) > 1 else default
    return default
