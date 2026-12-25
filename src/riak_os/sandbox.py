"""Preview files stay inside a dedicated directory; no host filesystem browser."""
from __future__ import annotations
import ast
import math
import operator
import os
from pathlib import Path, PureWindowsPath
import stat
import uuid


def lab_directory(workspace: Path) -> Path:
    workspace = workspace.resolve()
    path = workspace / ".riak-lab"
    if not path.resolve().is_relative_to(workspace):
        raise ValueError("The lab directory must stay inside the workspace")
    path.mkdir(exist_ok=True)
    return path


class Sandbox:
    MAX_TEXT = 1024 * 1024

    def __init__(self, root: Path):
        if root.is_symlink() or (root.exists() and root.resolve() != root.absolute()):
            raise ValueError("The preview folder cannot be a link")
        root.mkdir(parents=True, exist_ok=True)
        self.root = root.resolve()

    def path(self, relative: str) -> Path:
        if not isinstance(relative, str) or not relative or len(relative) > 240:
            raise ValueError("Enter a short file name")
        if "\\" in relative or ":" in relative or PureWindowsPath(relative).is_absolute():
            raise ValueError("Use a name inside Preview files")
        parts = relative.split("/")
        reserved = {"CON", "PRN", "AUX", "NUL"} | {f"{a}{n}" for a in ("COM", "LPT") for n in range(1, 10)}
        if any(part in ("", ".", "..") or part != part.strip() or part.endswith(".")
               or any(ord(char) < 32 or char in '<>"|?*' for char in part)
               or part.split(".")[0].upper() in reserved for part in parts):
            raise ValueError("Choose a normal file name without paths or reserved characters")
        if self.root.resolve() != self.root:
            raise ValueError("The preview folder was replaced with a link")
        target = self.root.joinpath(*parts)
        for component in [target, *list(target.parents)[:len(parts) - 1]]:
            if component.is_symlink():
                raise ValueError("Links are not opened by the preview")
            if component.exists():
                info = component.stat(follow_symlinks=False)
                if getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 1024):
                    raise ValueError("Linked folders are not opened by the preview")
                if component.is_file() and info.st_nlink > 1:
                    raise ValueError("Linked files are not opened by the preview")
        if not target.resolve().is_relative_to(self.root):
            raise ValueError("That path leaves Preview files")
        return target

    def write_text(self, relative: str, text: str) -> Path:
        encoded = text.encode("utf-8")
        if len(encoded) > self.MAX_TEXT:
            raise ValueError("Preview notes are limited to 1 MB")
        target = self.path(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        self.path(relative)
        temporary = target.with_name(target.name + "." + uuid.uuid4().hex + ".tmp")
        try:
            with temporary.open("xb") as output:
                output.write(encoded)
                output.flush()
                os.fsync(output.fileno())
            self.path(relative)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        return target

    def read_text(self, relative: str) -> str:
        target = self.path(relative)
        if target.stat().st_size > self.MAX_TEXT:
            raise ValueError("That file is too large for Preview notes")
        return target.read_text(encoding="utf-8")

    def mkdir(self, relative: str) -> None:
        self.path(relative).mkdir(parents=True, exist_ok=True)

    def entries(self, relative: str = "") -> list[dict]:
        folder = self.path(relative) if relative else self.root
        if folder.resolve() != folder or not folder.is_relative_to(self.root):
            raise ValueError("Linked folders are not opened by the preview")
        result = []
        for child in sorted(folder.iterdir(), key=lambda item: (not item.is_dir(), item.name.casefold())):
            name = child.relative_to(self.root).as_posix()
            try:
                safe = self.path(name)
                result.append(dict(name=child.name, path=name, directory=safe.is_dir(),
                                   size=0 if safe.is_dir() else safe.stat().st_size))
            except (ValueError, OSError):
                continue
        return result


def calculate(expression: str) -> int | float:
    """A small arithmetic evaluator, with no Python names, calls, or attributes."""
    if not expression.strip() or len(expression) > 120:
        raise ValueError("Enter an arithmetic expression of up to 120 characters")
    tree = ast.parse(expression, mode="eval")
    operations = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
                  ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
                  ast.Pow: operator.pow}
    def evaluate(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            result = node.value
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            result = evaluate(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        elif isinstance(node, ast.BinOp) and type(node.op) in operations:
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 12:
                raise ValueError("Use an exponent between -12 and 12")
            result = operations[type(node.op)](left, right)
        else:
            raise ValueError("Only numbers, brackets, and arithmetic operators are allowed")
        if type(result) not in (int, float) or not math.isfinite(result) or abs(result) > 1e100:
            raise ValueError("The result is outside the preview calculator's range")
        return result
    return evaluate(tree.body)
