import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

fman = types.ModuleType('fman')
for name in ('DirectoryPaneCommand', 'DirectoryPaneListener'):
    setattr(fman, name, type(name, (), {}))
fman.QuicksearchItem = lambda *a, **k: types.SimpleNamespace(value=a[0], title=a[1])
fman.show_alert = lambda message: None
fman.show_status_message = lambda message: None
fman.show_quicksearch = lambda callback: None
url = types.ModuleType('fman.url')
url.as_human_readable = str
url.as_url = str
url.splitscheme = lambda value: ('', value)
url.basename = lambda value: Path(value).name
url.dirname = lambda value: str(Path(value).parent)
fs = types.ModuleType('fman.fs')
for name in ('FileSystem', 'Column'):
    setattr(fs, name, type(name, (), {}))
fs.cached = lambda function: function
sys.modules.update({'fman': fman, 'fman.url': url, 'fman.fs': fs})

import tortoise_git as plugin


class GitLookupTests(unittest.TestCase):
    def test_path_wins(self):
        with patch.object(plugin.shutil, 'which', return_value='C:/Git/bin/git.exe'), patch.object(plugin, '_read_registry') as registry:
            self.assertEqual(plugin._find_git(), 'C:/Git/bin/git.exe')
            registry.assert_not_called()

    def test_git_for_windows_install_path(self):
        with patch.object(plugin.shutil, 'which', return_value=None), patch.object(plugin, '_read_registry', side_effect=[['C:/Git'], []]), patch.object(plugin.os.path, 'isfile', return_value=True):
            self.assertEqual(plugin._find_git(), plugin.os.path.join('C:/Git', 'cmd', 'git.exe'))

    def test_tortoise_git_msysgit(self):
        with patch.object(plugin.shutil, 'which', return_value=None), patch.object(plugin, '_read_registry', side_effect=[[], ['C:/Git/bin']]), patch.object(plugin.os.path, 'isfile', return_value=True):
            self.assertEqual(plugin._find_git(), plugin.os.path.join('C:/Git/bin', 'git.exe'))

    def test_empty_values_skipped_and_none_when_absent(self):
        with patch.object(plugin.shutil, 'which', return_value=None), patch.object(plugin, '_read_registry', return_value=['']), patch.object(plugin.os.path, 'isfile') as isfile:
            self.assertIsNone(plugin._find_git())
            isfile.assert_not_called()

    def test_tortoise_proc_registry_fallback(self):
        with patch.object(plugin.shutil, 'which', return_value=None), patch.object(plugin, '_read_registry', return_value=['C:/TortoiseGit/TortoiseGitProc.exe']), patch.object(plugin.os.path, 'isfile', return_value=True):
            self.assertEqual(plugin._find_tortoise_git_proc(), 'C:/TortoiseGit/TortoiseGitProc.exe')

    def test_missing_git_guards_git_dependent_commands(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / '.git').mkdir()
            target = root / 'file.txt'
            target.write_text('file')
            (root / '.gitignore').write_text('file.txt\n')
            class Pane:
                def get_path(self): return str(root)
                def get_selected_files(self): return [str(target)]
                def get_file_under_cursor(self): return None
                def reload(self): pass
            original = (root / '.gitignore').read_text()
            for command, choose in ((plugin.GitStatus, None), (plugin.IgnoreAdd, 'local'), (plugin.IgnoreRemove, 'yes')):
                alerts = []
                cmd = command(); cmd.pane = Pane()
                with patch.object(plugin, 'show_alert', side_effect=alerts.append), patch.object(plugin, '_find_git', return_value=None), patch.object(plugin, '_choose', return_value=choose):
                    cmd()
                self.assertEqual(alerts, ['git.exe not found. Install Git for Windows or add it to PATH.'])
                self.assertEqual((root / '.gitignore').read_text(), original)

    def test_ignore_remove_without_restage_works_without_git(self):
        with TemporaryDirectory() as temp:
            root = Path(temp); (root / '.git').mkdir()
            target = root / 'file.txt'; target.write_text('file')
            (root / '.gitignore').write_text('file.txt\n')
            class Pane:
                def get_selected_files(self): return [str(target)]
                def get_file_under_cursor(self): return None
                def reload(self): pass
            cmd = plugin.IgnoreRemove(); cmd.pane = Pane()
            with patch.object(plugin, '_find_git', return_value=None), patch.object(plugin, '_choose', return_value='no'):
                cmd()
            self.assertEqual((root / '.gitignore').read_text(), '')

    def test_status_outside_repo_keeps_repository_alert(self):
        cmd = plugin.GitStatus()
        class Pane:
            def get_path(self): return 'C:/outside'
        cmd.pane = Pane()
        alerts = []
        with patch.object(plugin, 'show_alert', side_effect=alerts.append), patch.object(plugin, '_find_git', return_value=None):
            cmd()
        self.assertEqual(alerts, ['Not inside a Git repository.'])


if __name__ == '__main__':
    unittest.main()

