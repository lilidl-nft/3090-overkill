"""Apply unified diffs to an in-memory tree. See SPEC.md."""


class PatchError(ValueError):
    """``file`` is the path being patched (or None) and ``hunk`` the 1-based hunk number (or None)."""

    def __init__(self, message, file=None, hunk=None):
        super().__init__(message)
        self.file = file
        self.hunk = hunk


def apply_patch(files, patch, *, reverse=False):
    raise NotImplementedError
