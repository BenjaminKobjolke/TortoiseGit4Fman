"""Run the plugin's ignore and status commands against real Git in disposable repositories."""
import shutil
import subprocess
from pathlib import Path

import pytest

from fman_doubles import FakePane

TRACKED = "tracked file.txt"


class Repository:
    """Disposable repository with one committed file."""

    def __init__(self, git: str, root: Path) -> None:
        self.git_executable = git
        self.root = root
        root.mkdir(parents=True)
        self.git("init", "-q")
        self.write(TRACKED)
        self.commit_all()

    def git(self, *args: str) -> str:
        return subprocess.run([self.git_executable, *args], cwd=self.root, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10, check=True).stdout.strip()

    def write(self, name: str, text: str = "base") -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def commit_all(self) -> None:
        self.git("add", "--all")
        self.git("commit", "-qm", "baseline")

    def indexed(self) -> list[str]:
        return self.git("ls-files").splitlines()

    def ignored(self) -> list[str]:
        return (self.root / ".gitignore").read_text(encoding="utf-8").splitlines()


@pytest.fixture
def make_repository(tmp_path, monkeypatch):
    git = shutil.which("git")
    if not git:
        pytest.fail("Git for Windows is required for integration tests")
    # The plugin inherits this process's environment, so isolate Git here and not per call.
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    settings = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": str(tmp_path / "gitconfig"), "GIT_TERMINAL_PROMPT": "0"}
    for role in ("AUTHOR", "COMMITTER"):
        settings |= {f"GIT_{role}_NAME": "Test", f"GIT_{role}_EMAIL": "test@example.invalid"}
    for name, value in settings.items():
        monkeypatch.setenv(name, value)
    return lambda name: Repository(git, tmp_path / name)


@pytest.fixture
def repository(make_repository):
    return make_repository("repo with spaces")


@pytest.fixture
def messages(plugin, monkeypatch):
    recorded = []
    monkeypatch.setattr(plugin, "show_status_message", recorded.append)
    return recorded


@pytest.fixture
def run_command(plugin, messages, monkeypatch):
    """Run a command on a pane, answering its quicksearch with `choice` (None cancels)."""
    def run(command_class, pane, choice=None):
        def quicksearch(get_items):
            if choice is None:
                return None
            assert choice in [item.value for item in get_items("")]
            return "", choice
        monkeypatch.setattr(plugin, "show_quicksearch", quicksearch)
        command = command_class()
        command.pane = pane
        command()
        return pane
    return run


@pytest.fixture
def list_status(plugin):
    """Return {path: (code, name, real path)} as fman would list it after GitStatus."""
    def listing(pane):
        scheme, path = plugin.splitscheme(pane.get_path())
        filesystem = plugin.GitStatusFS()
        assert scheme == filesystem.scheme
        rows = {}
        for child in filesystem.iterdir(path):
            url = scheme + path + child
            real_path = plugin.as_human_readable(filesystem.resolve(path + child))
            rows[plugin.GitStatusPath().get_str(url)] = (plugin.Status().get_str(url), plugin.Name().get_str(url), real_path)
        return rows
    return listing


@pytest.mark.parametrize("target, indexed_file", [(TRACKED, TRACKED), ("some folder", "some folder/inner file.txt")])
def test_ignore_add_untracks_and_keeps_working_files(plugin, repository, run_command, target, indexed_file):
    repository.write("some folder/inner file.txt")
    repository.commit_all()
    assert indexed_file in repository.indexed()

    pane = run_command(plugin.IgnoreAdd, FakePane(repository.root, [repository.root / target]), "local")

    assert repository.ignored() == [target]
    assert indexed_file not in repository.indexed()
    assert (repository.root / indexed_file).read_text(encoding="utf-8") == "base"
    assert repository.git("check-ignore", "--", indexed_file)
    assert pane.reloads == 1


def test_ignore_add_filename_only_and_duplicate(plugin, repository, run_command, messages):
    target = repository.write("some folder/new file.txt")
    pane = FakePane(repository.root, [target])

    run_command(plugin.IgnoreAdd, pane, "filename")
    run_command(plugin.IgnoreAdd, pane, "filename")

    assert repository.ignored() == ["new file.txt"]
    assert messages == ["Added to .gitignore: new file.txt", "Nothing added (already ignored: new file.txt)"]


def test_ignore_add_uses_nearest_repository(plugin, repository, make_repository, run_command):
    nested = make_repository("repo with spaces/nested repo")
    target = nested.write("sub folder/new file.txt")

    run_command(plugin.IgnoreAdd, FakePane(nested.root, [target]), "local")

    assert nested.ignored() == ["sub folder/new file.txt"]
    assert not (repository.root / ".gitignore").exists()


@pytest.mark.parametrize("choice, tracked", [("no", False), ("yes", True)])
def test_ignore_remove_restages_only_on_request(plugin, repository, run_command, choice, tracked):
    pane = FakePane(repository.root, [repository.root / TRACKED])
    run_command(plugin.IgnoreAdd, pane, "local")

    run_command(plugin.IgnoreRemove, pane, choice)

    assert repository.ignored() == []
    assert (TRACKED in repository.indexed()) is tracked
    assert (repository.root / TRACKED).exists()


@pytest.mark.parametrize("command_name", ["IgnoreAdd", "IgnoreRemove"])
@pytest.mark.parametrize("selected, expected_messages", [([TRACKED], 0), ([], 1)], ids=["cancelled", "empty selection"])
def test_cancelled_or_empty_selection_changes_nothing(plugin, repository, run_command, messages, command_name, selected, expected_messages):
    repository.write(".gitignore", TRACKED + "\n")
    before = repository.git("status", "--porcelain"), repository.indexed(), repository.ignored()

    pane = run_command(getattr(plugin, command_name), FakePane(repository.root, [repository.root / name for name in selected]))

    assert (repository.git("status", "--porcelain"), repository.indexed(), repository.ignored()) == before
    assert (repository.root / TRACKED).exists()
    assert len(messages) == expected_messages
    assert pane.reloads == 0


def test_status_lists_every_change_kind(plugin, repository, run_command, list_status, messages):
    repository.write("old name.txt", "content that Git can match as a rename\n")
    repository.commit_all()
    repository.write(TRACKED, "modified")
    repository.write("staged file.txt")
    repository.git("add", "--", "staged file.txt")
    repository.git("mv", "old name.txt", "new name.txt")
    repository.write("untracked file.txt")

    # Started from a subfolder: the listing still covers the whole repository.
    subfolder = repository.root / "empty folder"
    subfolder.mkdir()
    rows = list_status(run_command(plugin.GitStatus, FakePane(subfolder)))

    expected = {TRACKED: " M", "staged file.txt": "A ", "new name.txt": "R ", "untracked file.txt": "??"}
    assert rows == {name: (code, name, str(repository.root / name)) for name, code in expected.items()}
    assert messages == ["Git status: 4 changed file(s)"]


def test_status_of_clean_repository_shows_placeholder(plugin, repository, run_command):
    pane = run_command(plugin.GitStatus, FakePane(repository.root))

    _, path = plugin.splitscheme(pane.get_path())
    assert list(plugin.GitStatusFS().iterdir(path)) == ["/placeholder"]
    assert plugin.Name().get_str(pane.get_path() + "/placeholder") == "Working tree clean"


def test_status_keeps_repositories_independent(plugin, make_repository, run_command, list_status):
    panes = {}
    for name in ("first", "second"):
        repository = make_repository(name)
        repository.write(f"{name} change.txt")
        panes[name] = run_command(plugin.GitStatus, FakePane(repository.root))

    for name, pane in panes.items():
        assert list(list_status(pane)) == [f"{name} change.txt"]
