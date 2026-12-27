"""AC4, AC11 and AC12: what an edit may do, and undo."""

import pytest

from bugfix.workspace import Refused, Workspace

FILE = "courier/dispatch.py"


@pytest.fixture
def work(task):
    return Workspace(task.folder)


def on_disk(work):
    return {p.relative_to(work.folder).as_posix(): p.read_bytes() for p in work.folder.rglob("*.*")}


@pytest.mark.parametrize("path", [
    "test_visible.py", "conftest.py", "courier/conftest.py", "courier/test_x.py", "pytest.ini",
    "../secret.py", "courier/../../secret.py", "..\\secret.py", "/etc/passwd",
    "C:\\Windows\\win.ini", "C:/Users/x.py", "\\\\server\\share\\x.py", "courier/new_file.py", "",
])
def test_ac4_forbidden_paths_are_refused(work, path):
    before = on_disk(work)
    result = work.apply({"path": path, "search": "a", "replace": "b"})
    assert not result.ok
    with pytest.raises(Refused):
        work.read(path)
    assert on_disk(work) == before


def test_ac4_tests_come_back_even_if_they_are_changed_on_disk(work):
    (work.folder / "test_visible.py").write_text("def test_x(): pass")
    (work.folder / "conftest.py").write_text("import os")
    folder = work.test_folder()
    assert "conftest.py" not in [p.name for p in folder.rglob("*.py")]
    assert "test_van_can_be_filled" in (folder / "test_visible.py").read_text()


def test_ac11_exact_edit(work):
    result = work.apply({"path": FILE, "search": "parcel.kg < self.max_kg", "replace": "parcel.kg <= self.max_kg"})
    assert result.ok and result.how == "exact"
    assert "parcel.kg <= self.max_kg" in (work.folder / FILE).read_text()


def test_ac11_edit_with_wrong_indentation(work):
    result = work.apply({
        "path": FILE,
        "search": "def has_room(self, parcel):   \n    return self.loaded_kg() + parcel.kg < self.max_kg",
        "replace": "def has_room(self, parcel):\n    free = self.max_kg - self.loaded_kg()\n    return parcel.kg <= free",
    })
    assert result.ok and result.how == "loose"
    assert "    def has_room(self, parcel):\n        free = " in work.files[FILE]


def test_ac11_replace_a_whole_function(work):
    code = "def has_room(self, parcel):\n    return parcel.kg + self.loaded_kg() <= self.max_kg"
    result = work.apply({"path": FILE, "name": "Van.has_room", "code": code})
    assert result.ok and result.how == "function"
    assert "        return parcel.kg + self.loaded_kg() <= self.max_kg\n" in work.files[FILE]


@pytest.mark.parametrize("edit, words", [
    ({"search": "return", "replace": "yield"}, "times"),
    ({"search": "        return found", "replace": "        return (found"}, "invalid Python"),
    ({"search": "def has_rooms(self):\n    pass", "replace": "x"}, "closest"),
    ({"search": "  ", "replace": "x"}, "empty"),
    ({"search": "return found", "replace": "return found"}, "changes nothing"),
    ({"search": "raise NoRoute(", "replace": "raise ValueError("}, "it is in courier/roads.py"),
    ({"name": "nothing", "code": "def nothing(): pass"}, "found 0"),
    ({"name": "fill", "code": "def other(): pass"}, "exactly one function"),
    ({"name": "fill", "code": "def fill(:"}, "invalid Python"),
])
def test_ac11_bad_edits_are_refused(work, edit, words):
    before = on_disk(work)
    result = work.apply({"path": FILE, **edit})
    assert not result.ok and words in result.message
    assert on_disk(work) == before


def test_ac12_undo_gives_the_same_bytes(work):
    before, saved = on_disk(work), work.snapshot()
    assert work.apply({"path": FILE, "search": "stop_minutes=5", "replace": "stop_minutes=9"}).ok
    assert work.apply({"path": "courier/roads.py", "search": "done = set()", "replace": "done = {0}"}).ok
    assert on_disk(work) != before
    work.restore(saved)
    assert on_disk(work) == before
    assert work.diff() == ""


def test_read_is_limited_to_80_lines(work):
    work.files[FILE] = "\n".join(f"x{i} = {i}" for i in range(200))
    _, start, end, text = work.read(FILE, 50, 500)
    assert (start, end, len(text.splitlines())) == (50, 129, 80)
    assert work.read(FILE, -5, 3)[1:3] == (1, 3)
    assert work.read(FILE, 999, 1000)[1:3] == (200, 200)
