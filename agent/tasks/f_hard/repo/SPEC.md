# patchlib

`apply_patch(files, patch, *, reverse=False) -> dict` applies the unified diff `patch` to `files`, a dict of path to text,
and returns a new dict. The input dict is never modified. Any problem raises `PatchError` and nothing is applied.

1. **Headers.** A file section starts with a `--- OLD` line directly followed by a `+++ NEW` line. Anything after a tab in
   those lines is a timestamp and is ignored. The first path component (`a/`, `b/`) is stripped. Other lines between sections
   (`diff --git`, `index`, prose) are ignored. A patch without any file section raises `PatchError`.
2. **Hunks.** `@@ -S[,N] +S[,N] @@ optional text`. A missing `N` is 1. The body is read **by the counts**, so a removed line
   whose text is `-- x` (shown as `--- x`) is a removal, not a header. A body that ends early, has an invalid prefix or
   exceeds the counts raises `PatchError`. A completely empty line in a body is an empty context line.
3. **Lines** are separated by `\n` only (a form feed or `\r` is ordinary text). `\ No newline at end of file` after a body
   line means that line has no trailing newline, on the side or sides it belongs to. A missing final newline is part of the
   content: it must match when locating a hunk and be reproduced in the output.
4. **Location.** The expected position is the old start line plus the shift found for the previous hunk of the same file (0 for
   the first). If the context and removed lines do not match there, try 1 line before, 1 after, 2 before, 2 after, and so on.
   A hunk may never start before the end of the previous hunk's old lines. No match raises `PatchError`.
5. With an old count of 0, `S` is the line **after which** the new lines go (0 is the top of the file). It applies only at the
   expected position, and raises if that is outside the file.
6. **Create / delete.** OLD `/dev/null` creates NEW, which must not exist. NEW `/dev/null` deletes OLD, whose content must be
   consumed entirely by the hunks. Otherwise OLD must exist, and if NEW differs the file is renamed; the target must not exist.
7. `reverse=True` undoes the patch: applying a patch and then reversing it gives back the original tree.
8. Sections apply in order, each one on the result of the previous ones.
9. `PatchError.file` is the path of the file being patched (OLD, or NEW when creating, as seen in the direction applied), and
   `PatchError.hunk` the 1-based number of the failing hunk within its section. For hunk syntax errors both are also set.
   `hunk` is None when the error is not about one hunk.
