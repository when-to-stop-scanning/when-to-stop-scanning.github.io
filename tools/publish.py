"""Push this folder to the GitHub Pages repository of the project page.

    python3 MIDL2027/Website/tools/publish.py -m "Update results"

Clones the Pages repository into a temporary folder, replaces its contents with
this folder (without .DS_Store and caches), commits and pushes to main. GitHub
then rebuilds https://when-to-stop-scanning.github.io/ within a minute or two.
Run tools/build.py first, so index.html carries the current numbers.
Needs the GitHub CLI (gh), signed in with push access to the organization.
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
REPO = 'when-to-stop-scanning/when-to-stop-scanning.github.io'
SKIP = shutil.ignore_patterns('.DS_Store', '__pycache__', '*.pyc', '.git')


def run(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, check=True, text=True, capture_output=True).stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('-m', '--message', required=True, help='commit message')
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        clone = Path(tmp) / 'site'
        run('gh', 'repo', 'clone', REPO, str(clone), '--', '--quiet')
        for entry in clone.iterdir():
            if entry.name != '.git':
                shutil.rmtree(entry) if entry.is_dir() else entry.unlink()
        shutil.copytree(SITE, clone, ignore=SKIP, dirs_exist_ok=True)
        run('git', 'add', '--all', cwd=clone)
        if not run('git', 'status', '--porcelain', cwd=clone):
            print('Nothing to publish: the repository already matches this folder.')
            return
        run('git', 'commit', '--quiet', '-m', args.message, cwd=clone)
        run('git', 'push', '--quiet', 'origin', 'HEAD:main', cwd=clone)
        print(run('git', 'log', '-1', '--format=%h %s', cwd=clone))
        print(f'Pushed to https://github.com/{REPO}')


if __name__ == '__main__':
    main()
