## TortoiseGit 4 fman

Plugin for [fman.io](https://fman.io) which interacts with Tortoise Git. It 
allows the usage of some very simple commands very quickly on the current
directory.

### Usage

The default hot key set is ```<Ctrl+G>```. You can change it by assigning the 
command ```list_git_commands``` to a key of your choice. Aftwerwards just click
in one of the character depending on the command.

#### Command

`List Git Commands` - This will show some commands that will open Tortoise Git
window in the current path in the selected pane.

So far the git commands available are:
- **A**dd
- Chec**k**out
- Clo**n**e
- **C**ommit
- **D**iff
- **I**nit
- **L**og Folder
- Log **F**ile
- **P**ull
- Pu**s**h
- **R**esolve Confilts
- I**g**nore Add
- Ignore Re**m**ove
- Stat**u**s

If you want more commands, just create a issue or do a pull request.

#### Ignore Add / Ignore Remove

Add or remove the selected file(s)/folder(s) (or file under cursor, if none
selected) to/from `.gitignore`. No TortoiseGit dialog involved — runs
directly against the repo.

- **Ignore Add** — asks whether to ignore by local path (relative to repo
  root) or by filename only (matches anywhere in the repo). If the target is
  currently tracked by git, it is untracked (`git rm --cached`) first.
- **Ignore Remove** — removes the matching `.gitignore` line(s) and optionally
  re-stages the path for tracking afterwards.

#### Status

Runs `git status --short` and shows the changed files directly in the current
pane (as a virtual `gitstatus://` listing) instead of opening TortoiseGit.
Columns: Name, Status code, Path. Opening an entry navigates to / opens the
real file. An empty repo shows a single "Working tree clean" row.

Status, Ignore Add, and Ignore Remove with re-stage need Git for Windows, found through PATH or the registry.
