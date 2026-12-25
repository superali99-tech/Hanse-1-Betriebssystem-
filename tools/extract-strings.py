#!/usr/bin/env python3
"""List all translatable _("..."), amount(n, "...", "...") and - in QML - qsTr("...") strings of the Nova apps.

Usage: tools/extract-strings.py [--missing de]
Uses the Python parser, so only real string literals passed to them count.
"""
import ast
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "novaos")


def strings() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for dirpath, _dirs, files in os.walk(ROOT):
        if "locale" in dirpath:
            continue
        for f in files:
            path = os.path.join(dirpath, f)
            if f.endswith(".qml"):
                for text in re.findall(r'\bqsTr\(("(?:[^"\\]|\\.)*")\)', open(path, encoding="utf-8").read()):
                    found.setdefault(json.loads(text), []).append(os.path.relpath(path, ROOT))
            if not f.endswith(".py"):
                continue
            tree = ast.parse(open(path, encoding="utf-8").read(), path)
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                    continue
                for arg in node.args[:1] if node.func.id == "_" else node.args[1:] if node.func.id == "amount" else []:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        found.setdefault(arg.value, []).append(os.path.relpath(path, ROOT))
    return found


if __name__ == "__main__":
    found = strings()
    if len(sys.argv) > 2 and sys.argv[1] == "--missing":
        sys.path.insert(0, os.path.join(ROOT, ".."))
        import importlib
        cat = importlib.import_module(f"novaos.locale.{sys.argv[2]}").MESSAGES
        missing = [s for s in found if s not in cat]
        for s in missing:
            print(repr(s))
        sys.exit(1 if missing else 0)
    for s in sorted(found):
        print(repr(s))
