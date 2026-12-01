"""Yalnızca açıklamaların değiştiğini kanıtlar: kodu git'teki HEAD sürümüyle açıklamasız karşılaştırır.

Kullanım: python -m tools.check_comments_only
"""
from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQL_TOKEN = re.compile(r"'(?:[^']|'')*'|--[^\n]*|\s+|.", re.S)


def python_code(source: str) -> str:
    """Belge metinleri (docstring) çıkarılmış sözdizim ağacı; normal açıklamalar ağaçta zaten yoktur."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(node) is not None:
            node.body = node.body[1:] or [ast.Pass()]
        elif isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            node.body = node.body or [ast.Pass()]
    return ast.dump(tree)


def sql_code(source: str) -> str:
    """Açıklaması silinmiş, boşlukları teke indirilmiş SQL; tırnak içindeki metne dokunmaz."""
    parts = [" " if token.isspace() or token.startswith("--") else token for token in SQL_TOKEN.findall(source)]
    return re.sub(r" +", " ", "".join(parts)).strip()


def main() -> None:
    changed = subprocess.run(["git", "diff", "--name-only", "HEAD", "--", "*.py", "*.sql"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.split()
    broken = []
    for name in changed:
        old = subprocess.run(["git", "show", f"HEAD:{name}"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
        new = (ROOT / name).read_text(encoding="utf-8")
        strip = python_code if name.endswith(".py") else sql_code
        if strip(old) != strip(new):
            broken.append(name)
    print(f"{len(changed)} dosya değişti, kodu değişen: {broken or 'yok'}")
    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
