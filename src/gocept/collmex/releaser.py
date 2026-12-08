"""zest.releaser integration for the scriv-managed changelog.

Registered in the ``[tool.zest-releaser]`` section of ``pyproject.toml``:

- ``prereleaser.before`` and ``postreleaser.before`` disable zest.releaser's
  own history file handling: the changelog belongs to scriv. zest.releaser
  would otherwise rewrite the last heading (adding the release date) or
  re-insert an ``(unreleased)`` section, neither of which exists in the
  fragment-based workflow.

- ``prereleaser.middle`` collects the fragments from ``changelog.d`` into
  ``CHANGES.rst``, using the release version zest.releaser just asked for.
  The version is passed explicitly, as ``pyproject.toml`` is only updated
  with the release version later on.

- ``prereleaser.after`` and ``postreleaser.after`` update ``uv.lock``
  for the changed version in ``pyproject.toml`` and commit it (and push
  it in the post-release case), since zest.releaser has already made
  its own commit and push at that point. In the pre-release case the
  lock file commit is included in the tag created right afterwards.

The hooks require gocept.collmex (this package), scriv and uv to be
installed in the same environment as zest.releaser, e.g. by running
releases via ``uv run fullrelease``.
"""

import subprocess
import sys


def disable_history_update(data):
    """Let scriv own CHANGES.rst, zest.releaser should not touch it."""
    if data["name"] != "gocept.collmex":
        return
    data["update_history"] = False


def collect_changelog(data):
    """Collect the changelog fragments with the version to be released."""
    if data["name"] != "gocept.collmex":
        return
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "scriv",
            "collect",
            "--version",
            data["new_version"],
        ],
        cwd=data["workingdir"],
        check=False,
    )
    if result.returncode == 2:
        # No fragments pending, e.g. a release without user-visible
        # changes.
        return
    if result.returncode:
        raise RuntimeError(
            "scriv collect failed with exit code "
            f"{result.returncode}, is scriv installed?"
        )


def update_uv_lockfile_pre(data):
    """Update uv.lock for the release version and commit it.

    zest.releaser has already committed the release version bump (and
    the collected changelog) when this runs; the commit made here is
    included in the release tag created right afterwards.
    """
    subprocess.check_call(["uv", "lock"], cwd=data["workingdir"])
    subprocess.check_call(
        ["git", "commit", "-a", "-m", "release: update lock file"],
        cwd=data["workingdir"],
    )


def update_uv_lockfile_post(data):
    """Update uv.lock for the next development version, commit and push.

    zest.releaser has already committed and pushed the development
    version bump when this runs.
    """
    update_uv_lockfile_pre(data)
    subprocess.check_call(["git", "push"], cwd=data["workingdir"])
