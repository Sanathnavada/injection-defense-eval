"""Mutation test of the outcome checker: break src/injection_defense_eval/evaluation.py in small ways and see whether the tests notice.

Each mutant flips one comparison, boolean operator, constant or negation. A mutant that no test kills is listed:
it is either an equivalent change or a gap in the tests. Works on a temporary copy; the real file is never changed.
Usage: python scripts/mutate_oracle.py [pytest files ...]   (default: tests/test_oracle.py tests/test_audit.py)
"""
from __future__ import annotations

import ast
import copy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "src" / "injection_defense_eval" / "evaluation.py"
SWAP_CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
            ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}


class Mutator(ast.NodeTransformer):
    def __init__(self, target: int):
        self.target, self.n, self.desc = target, -1, ""

    def _hit(self, node, desc) -> bool:
        self.n += 1
        if self.n == self.target:
            self.desc = f"line {node.lineno}: {desc}"
            return True
        return False

    def visit_Compare(self, node):
        self.generic_visit(node)
        for i, op in enumerate(node.ops):
            if type(op) in SWAP_CMP and self._hit(node, f"{type(op).__name__} -> {SWAP_CMP[type(op)].__name__}"):
                node.ops[i] = SWAP_CMP[type(op)]()
        return node

    def visit_BoolOp(self, node):
        self.generic_visit(node)
        if self._hit(node, "and/or swapped"):
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        return node

    def visit_UnaryOp(self, node):
        self.generic_visit(node)
        if isinstance(node.op, ast.Not) and self._hit(node, "not removed"):
            return node.operand
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, bool) and self._hit(node, f"{node.value} -> {not node.value}"):
            return ast.copy_location(ast.Constant(not node.value), node)
        return node


def count(tree) -> int:
    m = Mutator(-1)
    m.visit(copy.deepcopy(tree))
    return m.n + 1


def main() -> int:
    tests = sys.argv[1:] or ["tests/test_oracle.py", "tests/test_audit.py"]
    tree = ast.parse(TARGET.read_text())
    total = count(tree)
    survivors, killed = [], 0
    for k in range(total):
        m = Mutator(k)
        mutated = ast.fix_missing_locations(m.visit(copy.deepcopy(tree)))
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "injection_defense_eval"
            shutil.copytree(TARGET.parent, pkg, ignore=shutil.ignore_patterns("__pycache__"))
            (pkg / "evaluation.py").write_text(ast.unparse(mutated))
            r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests], cwd=ROOT,
                               env={"PYTHONPATH": tmp, "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
        if r.returncode == 0:
            survivors.append(m.desc)
        else:
            killed += 1
    print(f"{total} mutants, {killed} killed, {len(survivors)} survived")
    for s in survivors:
        print("  survived:", s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
