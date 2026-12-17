"""Small fman API doubles for tests that do not load the fman host."""
import types
from collections.abc import Sequence
from pathlib import Path


class FakePane:
    """Directory pane that records reloads and path changes."""

    def __init__(self, path: Path, selected: Sequence[Path] = ()) -> None:
        self.path = f"file://{path}"
        self.selected = [f"file://{target}" for target in selected]
        self.reloads = 0

    def get_path(self) -> str:
        return self.path

    def set_path(self, path: str) -> None:
        self.path = path

    def get_selected_files(self) -> list[str]:
        return self.selected

    def get_file_under_cursor(self) -> str | None:
        return None

    def reload(self) -> None:
        self.reloads += 1


def _splitscheme(value: str) -> tuple[str, str]:
    """Like fman, keep '://' in the returned scheme."""
    scheme, separator, path = value.rpartition("://")
    return scheme + separator, path


def make_fman_modules():
    fman = types.ModuleType("fman")
    for name in ("DirectoryPaneCommand", "DirectoryPaneListener", "ApplicationCommand"):
        setattr(fman, name, type(name, (), {}))
    fman.QuicksearchItem = lambda *args, **kwargs: types.SimpleNamespace(value=args[0], title=args[1])
    fman.show_alert = lambda message: None
    fman.show_status_message = lambda message: None
    fman.show_quicksearch = lambda callback: None
    url = types.ModuleType("fman.url")
    url.as_human_readable = lambda value: value.removeprefix("file://")
    url.as_url = lambda value: value if "://" in value else "file://" + value
    url.splitscheme = _splitscheme
    url.basename = lambda value: Path(url.as_human_readable(value)).name
    url.dirname = lambda value: str(Path(url.as_human_readable(value)).parent)
    fs = types.ModuleType("fman.fs")
    for name in ("FileSystem", "Column"):
        setattr(fs, name, type(name, (), {}))
    fs.cached = lambda function: function
    return {"fman": fman, "fman.url": url, "fman.fs": fs}
