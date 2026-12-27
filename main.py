#!/usr/bin/env python3
"""Balanced brackets checker (make.fun: first to pass).

Reads the single input file /input/<id>.in and writes /output/<id>.out
with one lowercase "true" or "false" plus LF per input line, in order.

Rules implemented exactly:
  * A line ends at an LF (0x0A) and nowhere else. Every line ends with an
    LF, the last one too; empty lines may stand anywhere, first and last
    included (a file whose last line is empty ends in two LFs).
  * Only the six ASCII bracket bytes ( ) [ ] { } count, wherever they
    stand: inside quotes, after a backslash, in comments or tags. Every
    other character is ignored entirely, including angle brackets, wide
    or ornamental brackets of other scripts, and entities like &#40;.
  * A line is balanced iff every opener is closed by the matching kind
    later on the same line and brackets close in reverse order of
    opening. A closer with nothing open, an opener left open, or kinds
    that cross (as in ([)]) each make the line unbalanced. A line with
    no bracket at all (including the empty line) is balanced.

Design: work on raw bytes throughout. The six bracket bytes and LF are
ASCII, and UTF-8 multibyte sequences never contain bytes below 0x80, so
no character of any script, emoji, byte-order mark, NUL, vertical tab,
form feed, U+0085, U+2028 or U+2029 can be mistaken for a bracket or a
line break, and none of them can affect an answer. No decoding is done
at all, so nothing depends on the text layer.

Speed: bytes.translate first deletes every byte except the six brackets
and LF (C speed over the whole file, at most 12,000,000 bytes), so the
Python loop afterwards only ever touches bracket bytes. Nesting is
tracked with an explicit bytearray stack, never recursion, so nests of
10,800 (or far more) open brackets are fine. Output is built as a list
of byte strings and written in one write.
"""

import os

# Byte values of the six brackets.
LPAREN = 0x28   # (
RPAREN = 0x29   # )
LBRACK = 0x5B   # [
RBRACK = 0x5D   # ]
LBRACE = 0x7B   # {
RBRACE = 0x7D   # }
LF = 0x0A       # \n, the only line terminator

# For each closer byte, the opener byte it must match. Stored as a flat
# table indexed by byte value (0 for openers, which are all < 0x80) so
# the per-bracket loop is a list index instead of a dict lookup.
_OPENER_FOR = [0] * 128
_OPENER_FOR[RPAREN] = LPAREN
_OPENER_FOR[RBRACK] = LBRACK
_OPENER_FOR[RBRACE] = LBRACE

# The only balanced two-bracket lines, for a constant-time fast path
# (the common case in files of many short lines).
_PAIRS = frozenset((b"()", b"[]", b"{}"))

# Every byte value except the six brackets and LF, for bytes.translate:
# deleting these leaves exactly the bytes that can affect an answer,
# with line structure (the LFs) preserved.
_DELETE = bytes(
    b for b in range(256)
    if b not in (LPAREN, RPAREN, LBRACK, RBRACK, LBRACE, RBRACE, LF)
)

_TRUE = b"true\n"
_FALSE = b"false\n"


def line_is_balanced(brackets):
    """True iff the bracket bytes of one line are balanced and nested.

    `brackets` holds only the six bracket bytes of the line, in order.
    Iterative stack scan: openers are pushed, a closer must match the
    most recent still-open opener (reverse order of opening).
    """
    n = len(brackets)
    # No brackets (including the empty line) is balanced; an odd
    # number of brackets can never pair up completely.
    if n == 0:
        return True
    if n & 1:
        return False
    if n == 2:
        return brackets in _PAIRS
    opener_for = _OPENER_FOR
    # A balanced line must start with an opener and end with a closer;
    # either check failing settles the line without scanning it. This
    # rejects e.g. a 40,000-bracket line opening with a closer in O(1).
    if opener_for[brackets[0]] or not opener_for[brackets[-1]]:
        return False
    stack = bytearray()
    push = stack.append
    pop = stack.pop
    for byte in brackets:
        opener = opener_for[byte]
        if not opener:
            # Not a closer, so it is one of the three openers.
            push(byte)
        elif stack and stack[-1] == opener:
            pop()
        else:
            # Closer with nothing open, or kinds crossing: unbalanced.
            # The verdict for this line is settled; later lines are
            # unaffected because each line gets a fresh stack.
            return False
    # Balanced iff nothing was left open.
    return not stack


def solve(data):
    """Return the exact output bytes for the raw input file bytes."""
    # Keep only brackets and LFs; every other byte is ignored entirely.
    kept = data.translate(None, _DELETE)
    if not kept:
        # No brackets and no LF. Per the brief every line ends with an
        # LF, so this is the empty file: zero lines, empty output.
        # (A file of only ignored characters cannot occur, since its
        # lines would still end with LFs, which are kept above.)
        if not data:
            return b""
        # Defensive: a lone line with no brackets and no trailing LF.
        return _TRUE
    lines = kept.split(b"\n")
    if kept.endswith(b"\n"):
        # The piece after the final LF is not a line: the file ends
        # with that LF, and no further line follows it. Dropping
        # exactly this one piece keeps a trailing empty line (file
        # ending in two LFs) as a real, empty, balanced line.
        lines.pop()
    # If the file (against the brief) lacks a trailing LF, the last
    # piece is a real final line and is kept as is.
    # Fast paths inline, with hoisted locals, for the max-size case
    # (500,000 lines): a line with no brackets is balanced and a
    # two-bracket line is balanced iff it is a matching pair, so
    # neither needs a function call or a stack. Everything else goes
    # through the full stack scan. Verdicts are identical either way.
    out = []
    append = out.append
    pairs = _PAIRS
    balanced = line_is_balanced
    for line in lines:
        if not line:
            append(_TRUE)
        elif len(line) == 2:
            append(_TRUE if line in pairs else _FALSE)
        else:
            append(_TRUE if balanced(line) else _FALSE)
    return b"".join(out)


def main():
    # The grader mounts the case at /input and /output and also names
    # those directories in MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR (the
    # local process driver points them elsewhere). Honor the variables
    # when set, fall back to /input and /output.
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"

    names = sorted(os.listdir(input_dir))
    # The input is the only file in the directory, named <id>.in.
    # Prefer a name ending in .in; fall back to the first file.
    name = None
    for candidate in names:
        if candidate.endswith(".in"):
            name = candidate
            break
    if name is None:
        if not names:
            return
        name = names[0]
    case_id = name[:-3] if name.endswith(".in") else name

    with open(os.path.join(input_dir, name), "rb") as handle:
        data = handle.read()

    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, case_id + ".out"), "wb") as handle:
        handle.write(solve(data))


if __name__ == "__main__":
    main()
