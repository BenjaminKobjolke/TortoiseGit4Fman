#
# Load the libraries that are used in these commands.
#
import os
import subprocess
import locale
import urllib.parse
from pathlib import Path
from fman import DirectoryPaneCommand, show_status_message, show_alert
from fman import DirectoryPaneListener
from fman import QuicksearchItem, show_quicksearch
from fman.url import as_human_readable, as_url, splitscheme, basename, dirname
from fman.fs import FileSystem, Column, cached


class GitInfo(DirectoryPaneListener):
    def on_path_changed(self):
        try:
            path_url = self.pane.get_path()
            scheme, _ = splitscheme(path_url)
            if scheme != 'file://':
                return
            cmd = 'git rev-parse --abbrev-ref HEAD'
            path = as_human_readable(path_url)
            result = subprocess.run(cmd, stdout=subprocess.PIPE, cwd=path, shell=True)
            branch = result.stdout.decode(locale.getpreferredencoding())[:-1]
            if branch != '':
                show_status_message('Git branch ' + branch)
            else:
                show_status_message('')
        except (NotADirectoryError, FileNotFoundError):
            pass

class Commit(DirectoryPaneCommand):
	def __call__(self):
            cmd = "/command:commit"
            pane_path = self.pane.get_path()
            path = as_human_readable(pane_path)
            arg_path = '/path:"{}"'.format(path)
            arg_close_on_end = '/closeonend={}'.format(2)
            exec_command = ["TortoiseGitProc.exe", cmd, arg_path, arg_close_on_end]

            show_status_message(' '.join(exec_command))
            subprocess.run(' '.join(exec_command))

class Revert(DirectoryPaneCommand):
	def __call__(self):
            cmd = "/command:revert"
            pane_path = self.pane.get_path()
            path = as_human_readable(pane_path)
            arg_path = '/path:"{}"'.format(path)
            arg_close_on_end = '/closeonend={}'.format(2)
            exec_command = ["TortoiseGitProc.exe", cmd, arg_path, arg_close_on_end]

            show_status_message(' '.join(exec_command))
            subprocess.run(' '.join(exec_command))

class Pull(DirectoryPaneCommand):
	def __call__(self):
            cmd = "/command:pull"
            pane_path = self.pane.get_path()
            path = as_human_readable(pane_path)
            arg_path = '/path:"{}"'.format(path)
            arg_close_on_end = '/closeonend={}'.format(2)
            exec_command = ["TortoiseGitProc.exe", cmd, arg_path, arg_close_on_end]

            show_status_message(' '.join(exec_command))
            subprocess.run(' '.join(exec_command))

class ListGitCommands(DirectoryPaneCommand):
    _git_commands = [
        QuicksearchItem('add', 'Add', highlight=range(0,1)),
        QuicksearchItem('switch', 'Checkout/Switch Branch', highlight=range(4,5)),
        QuicksearchItem('clone', 'Clone', highlight=range(3,4)),
        QuicksearchItem('commit', 'Commit', highlight=range(0,1)),
        QuicksearchItem('diff', 'Diff', highlight=range(0,1)),
        QuicksearchItem('repocreate', 'Init', highlight=range(0,1)),
        QuicksearchItem('log', 'Logs Folder', highlight=range(0,1)),
        QuicksearchItem('log_file', 'Logs File', highlight=range(5,6)),
        QuicksearchItem('pull', 'Pull', highlight=range(0,1)),
        QuicksearchItem('push', 'Push', highlight=range(2,3)),
        QuicksearchItem('resolve', 'Resolve Conflicts', highlight=range(0,1)),
        QuicksearchItem('stashsave', 'Stash Save', highlight=range(0,1)),
        QuicksearchItem('ignore_add', 'Ignore Add', highlight=range(1,2)),
        QuicksearchItem('ignore_remove', 'Ignore Remove', highlight=range(9,10)),
        QuicksearchItem('git_status', 'Status', highlight=range(4,5)),
    ]
    _git_keys = ['a', 'k', 'n', 'c', 'd', 'i', 'l', 'f', 'p', 's', 'r', 't', 'g', 'm', 'u']

    def _execute(self, command, path=None, close_on_end=2):
        arg_command = '/command:' + command
        if path is None:
            pane_path = self.pane.get_path()
            path = as_human_readable(pane_path)
        arg_path = '/path:"{}"'.format(path)
        arg_close_on_end = '/closeonend={}'.format(close_on_end)
        exec_command = ["TortoiseGitProc.exe", arg_command, arg_path,
                        arg_close_on_end]

        show_status_message(' '.join(exec_command))
        subprocess.run(' '.join(exec_command))

    def __call__(self):
        result = show_quicksearch(self._get_items)
        if result:
            query, value = result
            if value == 'log_file':
                file = self.pane.get_file_under_cursor()
                if file is None:
                    self._execute('log')
                else:
                    self._execute('log', as_human_readable(file))
            elif value in ('ignore_add', 'ignore_remove', 'git_status'):
                # Native fman commands, not TortoiseGitProc.exe commands.
                self.pane.run_command(value)
            else:
                self._execute(value)
        else:
            pass


    def _get_items(self, query):
        if not query:
            for command in self._git_commands:
                yield command
        else:
            option = query.lower()
            try:
                yield self._git_commands[self._git_keys.index(option)]
            except ValueError:
                # If it it not one of the letters, tries to filter
                for item in self._git_commands:
                    try:
                        index = item.title.lower().index(query.lower())
                        highlight = range(index, index + len(query))
                        yield QuicksearchItem(item.value, item.title, highlight=highlight)
                    except ValueError:
                        continue


#
# .gitignore management (ported from BKTools CMDScripts git_utils.py /
# add_to_git_ignore.py / remove_from_git_ignore.py, so it works without the
# external scripts or their venv).
#

def find_git_root(start_path):
    """Find the nearest parent directory containing a .git folder."""
    current = Path(start_path).resolve()
    if current.is_file():
        current = current.parent
    while current != current.parent:
        if (current / '.git').is_dir():
            return current
        current = current.parent
    return None


def get_git_entry(git_root, target_path):
    """Resolve path relative to git root with forward slashes."""
    relative_path = Path(target_path).resolve().relative_to(git_root)
    return str(relative_path).replace(os.sep, '/')


def read_gitignore(git_root):
    ignore_path = git_root / '.gitignore'
    if ignore_path.exists():
        return ignore_path.read_text(encoding='utf-8').splitlines()
    return []


def write_gitignore(git_root, lines):
    ignore_path = git_root / '.gitignore'
    ignore_path.write_text('\n'.join(lines + ['']), encoding='utf-8')


def is_tracked_in_git(git_root, target_path):
    try:
        entry = get_git_entry(git_root, target_path)
        result = subprocess.run(
            ['git', 'ls-files', '--', entry], cwd=str(git_root),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        return bool(result.stdout.decode(locale.getpreferredencoding(), errors='replace').strip())
    except (ValueError, subprocess.SubprocessError):
        return False


def remove_from_git(git_root, target_path):
    """git rm --cached the path (used before adding a tracked file to .gitignore)."""
    try:
        entry = get_git_entry(git_root, target_path)
        cmd = ['git', 'rm', '--cached']
        if Path(target_path).is_dir():
            cmd.append('-r')
        cmd.extend(['--', entry])
        result = subprocess.run(cmd, cwd=str(git_root), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return result.returncode == 0
    except (ValueError, subprocess.SubprocessError):
        return False


def add_to_gitignore(git_root, target_path, filename_only=False):
    """Add a path to .gitignore. Returns (entry, was_added)."""
    target_path = Path(target_path).resolve()
    if filename_only:
        entry = target_path.name
    else:
        try:
            entry = get_git_entry(git_root, target_path)
        except ValueError:
            entry = str(target_path).replace(os.sep, '/')

    entries = read_gitignore(git_root)
    if entry not in entries:
        entries.append(entry)
        write_gitignore(git_root, entries)
        return entry, True
    return entry, False


def find_matching_gitignore_entries(lines, git_root, target_path):
    """Indices of .gitignore lines that exactly match target_path (no glob matching)."""
    target_path = Path(target_path).resolve()
    entry = get_git_entry(git_root, target_path)
    name = target_path.name
    is_dir = target_path.is_dir()

    candidates = {entry, name, '/' + entry, '/' + name}
    if is_dir:
        candidates |= {entry + '/', name + '/', '/' + entry + '/', '/' + name + '/'}

    return [i for i, line in enumerate(lines) if line.strip() in candidates]


def stage_in_git(git_root, target_path):
    try:
        entry = get_git_entry(git_root, target_path)
        result = subprocess.run(
            ['git', 'add', '--', entry], cwd=str(git_root),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        return result.returncode == 0
    except (ValueError, subprocess.SubprocessError):
        return False


def _get_target_paths(pane):
    """Selected files, falling back to the file under the cursor."""
    urls = pane.get_selected_files()
    if not urls:
        cursor_url = pane.get_file_under_cursor()
        urls = [cursor_url] if cursor_url else []
    return [as_human_readable(url) for url in urls]


def _choose(options):
    """Show a quicksearch of (value, title) options. Returns the chosen value or None."""
    def _items(query):
        q = (query or '').lower()
        for value, title in options:
            if not q or q in title.lower() or q in value.lower():
                yield QuicksearchItem(value, title)
    result = show_quicksearch(_items)
    return result[1] if result else None


class IgnoreAdd(DirectoryPaneCommand):
    def __call__(self):
        targets = _get_target_paths(self.pane)
        if not targets:
            show_status_message('Ignore Add: no file selected')
            return

        choice = _choose([
            ('local', 'Local path (relative to repo)'),
            ('filename', 'Filename only (matches anywhere in repo)'),
        ])
        if choice is None:
            return
        filename_only = choice == 'filename'

        added, skipped, errors = [], [], []
        for target in targets:
            git_root = find_git_root(target)
            if git_root is None:
                errors.append(Path(target).name)
                continue
            if is_tracked_in_git(git_root, target):
                remove_from_git(git_root, target)
            entry, was_added = add_to_gitignore(git_root, target, filename_only=filename_only)
            (added if was_added else skipped).append(entry)

        message = 'Added to .gitignore: {}'.format(', '.join(added)) if added else 'Nothing added'
        if skipped:
            message += ' (already ignored: {})'.format(', '.join(skipped))
        if errors:
            message += ' | not in a git repo: {}'.format(', '.join(errors))
        show_status_message(message)
        self.pane.reload()


class IgnoreRemove(DirectoryPaneCommand):
    def __call__(self):
        targets = _get_target_paths(self.pane)
        if not targets:
            show_status_message('Ignore Remove: no file selected')
            return

        choice = _choose([
            ('no', 'Remove from .gitignore only'),
            ('yes', 'Remove from .gitignore and re-stage for tracking'),
        ])
        if choice is None:
            return
        restage = choice == 'yes'

        removed, not_found, errors = [], [], []
        for target in targets:
            git_root = find_git_root(target)
            if git_root is None:
                errors.append(Path(target).name)
                continue

            lines = read_gitignore(git_root)
            matches = find_matching_gitignore_entries(lines, git_root, target)
            if not matches:
                not_found.append(Path(target).name)
                continue

            for i in sorted(matches, reverse=True):
                del lines[i]
            write_gitignore(git_root, lines)
            removed.append(Path(target).name)
            if restage:
                stage_in_git(git_root, target)

        message = 'Removed from .gitignore: {}'.format(', '.join(removed)) if removed else 'Nothing removed'
        if not_found:
            message += ' (no entry for: {})'.format(', '.join(not_found))
        if errors:
            message += ' | not in a git repo: {}'.format(', '.join(errors))
        show_status_message(message)
        self.pane.reload()


#
# `git status --short` shown as a virtual filesystem in the pane, mirroring
# the FMANEverything plugin's FileSystem pattern. The repo root is encoded
# into the gitstatus:// path itself and the entries cache is keyed by repo
# root, so two panes (or two repos) don't clobber each other's listing.
#

def get_git_status_entries(git_root):
    """Run `git status --short -z` and parse into [{'code','path','real_path'}, ...].

    Uses -z (NUL-terminated, unquoted paths) so filenames with spaces/unicode
    don't need C-style quote parsing.
    """
    result = subprocess.run(
        ['git', 'status', '--short', '-z'], cwd=str(git_root),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    raw = result.stdout.decode(locale.getpreferredencoding(), errors='replace')
    tokens = raw.split('\0')

    entries = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if not token:
            i += 1
            continue
        code = token[:2]
        relpath = token[3:]
        i += 1
        if code[0] in ('R', 'C') or code[1] in ('R', 'C'):
            i += 1  # skip the ORIG_PATH token that follows rename/copy entries
        entries.append({
            'code': code,
            'path': relpath,
            'real_path': str(Path(git_root) / relpath),
        })
    return entries


def _gitstatus_encode_path(git_root, index=None):
    encoded_root = urllib.parse.quote(str(git_root), safe='')
    if index is None:
        return '/{}'.format(encoded_root)
    return '/{}/{}'.format(encoded_root, index)


def _gitstatus_parse_path(path):
    """'/<encoded_root>[/<tail>]' -> (repo_root_str, tail). tail is an index
    string, 'placeholder', or None (path is just the repo root)."""
    parts = [p for p in (path or '').split('/') if p]
    if not parts:
        return None, None
    return urllib.parse.unquote(parts[0]), (parts[1] if len(parts) > 1 else None)


class GitStatus(DirectoryPaneCommand):
    def __call__(self):
        pane_path = as_human_readable(self.pane.get_path())
        git_root = find_git_root(pane_path)
        if git_root is None:
            show_alert('Not inside a Git repository.')
            return

        entries = get_git_status_entries(git_root)
        GitStatusFS._cache[str(git_root)] = entries
        GitStatusFS._last_root = str(git_root)
        show_status_message('Git status: {} changed file(s)'.format(len(entries)))
        self.pane.set_path('gitstatus://' + _gitstatus_encode_path(git_root))


class GitStatusUpNavigation(DirectoryPaneListener):
    """Navigating up from the gitstatus:// listing lands on the bare scheme
    root (no repo encoded in the path anymore), which has nothing to list.
    Bounce back to the real repo folder instead of showing an empty pane."""
    def on_path_changed(self):
        url = self.pane.get_path()
        scheme, path = splitscheme(url)
        if scheme != GitStatusFS.scheme:
            return
        root, _tail = _gitstatus_parse_path(path)
        if root is None and GitStatusFS._last_root:
            self.pane.set_path(as_url(GitStatusFS._last_root))


class GitStatusOpenListener(DirectoryPaneListener):
    """Enter/double-click on a changed file in the gitstatus:// listing
    navigates to the file's real directory with the cursor on it, instead of
    launching the file's default application. Directories still open normally."""

    def _navigate_to_file(self, real_path):
        parent_dir = os.path.dirname(real_path)
        target_url = as_url(real_path)

        def callback():
            self.pane.place_cursor_at(target_url)

        self.pane.set_path(as_url(parent_dir), callback=callback)
        return parent_dir

    def _real_file_path(self, url):
        scheme, path = splitscheme(url)
        if scheme != GitStatusFS.scheme:
            return None
        item = GitStatusFS._get_item(path)
        if item is None or os.path.isdir(item['real_path']):
            return None
        return item['real_path']

    def on_doubleclicked(self, file_url):
        real_path = self._real_file_path(file_url)
        if real_path is None:
            return None
        self._navigate_to_file(real_path)
        return True

    def on_command(self, command_name, args):
        if command_name == 'open_file' and args and 'url' in args:
            real_path = self._real_file_path(args['url'])
            if real_path is not None:
                parent_dir = self._navigate_to_file(real_path)
                return 'open_directory', {'url': as_url(parent_dir)}
        return None


class GitStatusFS(FileSystem):
    scheme = 'gitstatus://'

    _cache = {}  # str(repo_root) -> list of entries, one slot per repo
    _last_root = None  # most recently opened repo, used to bounce back on "up"

    def get_default_columns(self, path):
        return 'tortoise_git.Name', 'tortoise_git.Status', 'tortoise_git.GitStatusPath'

    def iterdir(self, path):
        root, _ = _gitstatus_parse_path(path)
        if root is None:
            return
        GitStatusFS._last_root = root
        entries = GitStatusFS._cache.get(root)
        if entries is None:
            entries = get_git_status_entries(Path(root))
            GitStatusFS._cache[root] = entries
        if not entries:
            yield '/placeholder'
        else:
            for i in range(len(entries)):
                yield '/{}'.format(i)

    @staticmethod
    def _get_item(path):
        root, tail = _gitstatus_parse_path(path)
        if root is None or tail is None or not tail.isdigit():
            return None
        entries = GitStatusFS._cache.get(root)
        index = int(tail)
        if entries and 0 <= index < len(entries):
            return entries[index]
        return None

    def resolve(self, path):
        item = GitStatusFS._get_item(path)
        if item:
            return as_url(item['real_path'])
        return self.scheme + path

    @cached
    def is_dir(self, path):
        item = GitStatusFS._get_item(path)
        return os.path.isdir(item['real_path']) if item else False


class Status(Column):
    def get_str(self, url):
        scheme, path = splitscheme(url)
        if scheme == GitStatusFS.scheme:
            item = GitStatusFS._get_item(path)
            if item:
                return item['code']
        return ''


class Name(Column):
    def get_str(self, url):
        scheme, path = splitscheme(url)
        if scheme == GitStatusFS.scheme:
            _, tail = _gitstatus_parse_path(path)
            if tail == 'placeholder':
                return 'Working tree clean'
            item = GitStatusFS._get_item(path)
            if item:
                return os.path.basename(item['real_path'])
        return basename(url)


class GitStatusPath(Column):
    def get_str(self, url):
        scheme, path = splitscheme(url)
        if scheme == GitStatusFS.scheme:
            item = GitStatusFS._get_item(path)
            if item:
                return item['path']
        return dirname(url)
