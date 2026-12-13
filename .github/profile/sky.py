"""Every half hour: draw the street for the time in India and the weather in
Odisha, and publish it as the only commit on the `live` branch.

The workflow calls this as `python3 .github/profile/sky.py README.md`; the
README argument is ignored. It pushes with the token actions/checkout leaves in
the repo's git config. If anything goes wrong it says so and exits 0, so the
rest of the job (PR list, contribution graph) still runs.
"""
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIVE = ROOT / ".github" / "profile" / "street" / "live.py"


def run(*args, **kw):
    return subprocess.run(args, check=True, text=True, capture_output=True, cwd=ROOT, **kw).stdout.strip()


def ensure_packages():
    try:
        import numpy  # noqa: F401
        import PIL  # noqa: F401
        return
    except ImportError:
        pass
    cmd = [sys.executable, "-m", "pip", "install", "--quiet", "pillow", "numpy"]
    if subprocess.run(cmd).returncode != 0:
        subprocess.run(cmd + ["--break-system-packages"], check=True)


def main():
    ensure_packages()
    out = Path(tempfile.mkdtemp()) / "street.gif"
    subprocess.run([sys.executable, str(LIVE), str(out)], check=True, cwd=ROOT)
    blob = run("git", "hash-object", "-w", str(out))
    tree = subprocess.run(["git", "mktree"], input=f"100644 blob {blob}\tstreet.gif\n".encode(), check=True,
                          capture_output=True, cwd=ROOT).stdout.decode().strip()
    bot = "github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com"
    env = dict(os.environ, GIT_AUTHOR_NAME=bot[0], GIT_AUTHOR_EMAIL=bot[1],
               GIT_COMMITTER_NAME=bot[0], GIT_COMMITTER_EMAIL=bot[1])
    ist = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M IST")
    commit = run("git", "commit-tree", tree, "-m", f"street {ist}", env=env)
    run("git", "push", "-f", "origin", f"{commit}:refs/heads/live")
    print(f"live street published: {commit[:7]} ({ist})")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # never break the rest of the profile job
        detail = getattr(e, "stderr", "") or ""
        print(f"live street skipped: {e} {detail}".strip())
