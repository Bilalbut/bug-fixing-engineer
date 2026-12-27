"""The agent's copy of the project: safe reading, editing and undo."""

import ast
import difflib
import shutil
import textwrap
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath

READ_LINES = 80


class Refused(Exception):
    """The agent asked for something that is not allowed. The text says why."""


@dataclass(frozen=True)
class EditResult:
    ok: bool
    message: str
    how: str = ""  # which of the edit methods worked


class Workspace:
    def __init__(self, folder):
        self.folder = Path(folder).resolve()
        self.tests = {}
        self.files = {}
        for path in sorted(self.folder.rglob("*.py")):
            name = path.relative_to(self.folder).as_posix()
            # Tests sit at the top. Source files sit in the package folder.
            group = self.files if "/" in name else self.tests
            group[name] = path.read_text(encoding="utf-8")
        self.original = dict(self.files)

    # --- reading -------------------------------------------------------

    def check_path(self, path):
        """Return the clean name of a source file, or refuse."""
        name = str(path).strip().replace("\\", "/").removeprefix("./")
        if PurePosixPath(name).is_absolute() or PureWindowsPath(name).drive:
            raise Refused("absolute paths are not allowed")
        if ".." in name.split("/"):
            raise Refused("'..' is not allowed in a path")
        last = name.split("/")[-1]
        if last.startswith("test_") or last in ("conftest.py", "pytest.ini", "tox.ini"):
            raise Refused("test files and test settings are read-only")
        if name not in self.files:
            raise Refused(f"no source file named {name}. Files: {', '.join(self.files)}")
        real = self.folder / name
        if real.is_symlink() or not real.resolve().is_relative_to(self.folder):
            raise Refused("links are not allowed")
        return name

    def read(self, path, start=1, end=READ_LINES):
        """Return (name, first line, last line, text), at most 80 lines."""
        name = self.check_path(path)
        lines = self.files[name].splitlines()
        start = min(max(1, start), max(1, len(lines)))
        end = min(max(start, end), len(lines), start + READ_LINES - 1)
        return name, start, end, "\n".join(lines[start - 1:end])

    # --- editing -------------------------------------------------------

    def apply(self, edit):
        """Apply {"path", "search", "replace"} or {"path", "name", "code"}."""
        try:
            name = self.check_path(edit["path"])
            self.check_right_file(name, edit)
            if "code" in edit:
                new, how = swap_function(self.files[name], edit["name"], edit["code"])
            else:
                new, how = swap_text(self.files[name], edit["search"], edit["replace"])
            if new == self.files[name]:
                raise Refused("this edit changes nothing, because the old and the new text are the same. "
                              "The new text must hold your repair")
            ast.parse(new)
        except Refused as error:
            return EditResult(False, str(error))
        except (SyntaxError, ValueError) as error:
            return EditResult(False, f"the edit makes invalid Python: {error}")
        self._write(name, new)
        return EditResult(True, f"edited {name}", how)

    def check_right_file(self, name, edit):
        """A good edit for the wrong file is a common mistake, so name the right file."""
        text = edit.get("search", "").strip()
        if text and text not in self.files[name]:
            others = [other for other, source in self.files.items() if text in source]
            if others:
                raise Refused(f"this text is not in {name}, it is in {', '.join(others)}")

    def _write(self, name, text):
        self.files[name] = text
        (self.folder / name).write_text(text, encoding="utf-8", newline="\n")

    # --- undo and output -----------------------------------------------

    def snapshot(self):
        return dict(self.files)

    def restore(self, snapshot):
        for name, text in snapshot.items():
            if self.files[name] != text:
                self._write(name, text)

    def diff(self):
        lines = []
        for name, new in self.files.items():
            old = self.original[name]
            if new != old:
                lines += difflib.unified_diff(
                    old.splitlines(), new.splitlines(), f"a/{name}", f"b/{name}", lineterm=""
                )
        return "\n".join(lines)

    def test_folder(self):
        """Build a fresh folder from the original tests and the current source."""
        folder = self.folder.with_name(self.folder.name + "-test")
        build_folder(folder, {**self.files, **self.tests})
        return folder


def build_folder(folder, files):
    shutil.rmtree(folder, ignore_errors=True)
    for name, text in files.items():
        path = Path(folder) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def swap_text(text, search, replace):
    """Replace one piece of text. Return (new text, method)."""
    if not search.strip():
        raise Refused("the search text is empty")
    count = text.count(search)
    if count == 1:
        return text.replace(search, replace), "exact"
    if count > 1:
        raise Refused(f"the search text is found {count} times. Add more lines around it")
    return swap_loose(text, search, replace), "loose"


def swap_loose(text, search, replace):
    """Match whole lines, but ignore indentation and spaces at line ends."""
    lines = text.splitlines()
    wanted = clean_block(search)
    size = len(wanted)
    starts = [
        i for i in range(len(lines) - size + 1) if clean_block("\n".join(lines[i:i + size])) == wanted
    ]
    if len(starts) > 1:
        raise Refused(f"the search text is found {len(starts)} times. Add more lines around it")
    if not starts:
        raise Refused("the search text is not in the file. The closest lines are:\n"
                      + closest_lines(lines, wanted))
    start = starts[0]
    indent = common_indent(lines[start:start + size])
    new = [indent + line if line else "" for line in clean_block(replace)]
    return "\n".join(lines[:start] + new + lines[start + size:]) + "\n"


def clean_block(text):
    """Remove shared indentation, spaces at line ends and outer empty lines."""
    text = "\n".join(line.rstrip() for line in text.splitlines()).strip("\n")
    return textwrap.dedent(text).splitlines()


def common_indent(lines):
    filled = [line for line in lines if line.strip()]
    return min((line[:len(line) - len(line.lstrip())] for line in filled), key=len, default="")


def closest_lines(lines, wanted):
    size = max(1, len(wanted))
    target = "\n".join(wanted)

    def likeness(start):
        block = textwrap.dedent("\n".join(lines[start:start + size]))
        return difflib.SequenceMatcher(None, block, target).ratio()

    best = max(range(max(1, len(lines) - size + 1)), key=likeness)
    return "\n".join(lines[best:best + size][:20])


def swap_function(text, name, code):
    """Replace a whole function or method, found by its name in the syntax tree."""
    found = [node for label, node in functions_of(ast.parse(text)) if name in (label, node.name)]
    if len(found) != 1:
        raise Refused(f"found {len(found)} functions named {name}. Use Class.method or a real name")
    node = found[0]
    block = clean_block(code)
    new = ast.parse("\n".join(block)).body
    if len(new) != 1 or getattr(new[0], "name", None) != node.name:
        raise Refused(f"the code must be exactly one function named {node.name}")
    first = min([node.lineno] + [d.lineno for d in node.decorator_list])
    indent = " " * node.col_offset
    block = [indent + line if line else "" for line in block]
    lines = text.splitlines()
    return "\n".join(lines[:first - 1] + block + lines[node.end_lineno:]) + "\n", "function"


def functions_of(tree):
    """Yield (label, node). Methods get a label such as Cart.add."""
    kinds = (ast.FunctionDef, ast.AsyncFunctionDef)
    for node in tree.body:
        if isinstance(node, kinds):
            yield node.name, node
        elif isinstance(node, ast.ClassDef):
            for child in node.body:
                if isinstance(child, kinds):
                    yield f"{node.name}.{child.name}", child
