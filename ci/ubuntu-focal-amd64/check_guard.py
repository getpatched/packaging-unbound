"""Check the reviewed Focal source layout. This is not a runtime test."""
from pathlib import Path
import re
import sys

TOKEN = re.compile(r"""//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\w+|[^\s]""", re.S)
FUNCTION = "ds_create_dnskey_digest"


def tokens(text):
    return [t for t in TOKEN.findall(text) if not t.startswith(("/*", "//"))]


def checked(text):
    # The pinned definition has a flat body and no conditional compilation.
    # Require both boundaries and exclude prototypes, comments and string literals.
    items = tokens(text)
    bodies = []
    for pos, item in enumerate(items):
        if item != FUNCTION or items[pos + 1:pos + 2] != ["("]:
            continue
        try:
            end = items.index(")", pos + 2)
            if items[end + 1:end + 2] != ["{"]:
                continue
            body = items[end + 2:items.index("}", end + 2)]
        except ValueError:
            return False
        if any(t in body for t in ("{", "#")):
            return False
        bodies.append(body)
    if len(bodies) != 1:
        return False

    body = bodies[0]
    expected = tokens("""
        sldns_buffer_clear(b);
        if (!sldns_buffer_available(b, dnskey_rrset->rk.dname_len + dnskey_len - 2))
            return 0;
        sldns_buffer_write(b, dnskey_rrset->rk.dname, dnskey_rrset->rk.dname_len);
    """)
    if body.count("sldns_buffer_clear") != 1:
        return False
    start = body.index("sldns_buffer_clear")
    return ("sldns_buffer_write" not in body[:start]
            and body[start:start + len(expected)] == expected)


if __name__ == "__main__":
    if not checked(Path("validator/val_sigcrypt.c").read_text()):
        sys.exit("Expected the reviewed Focal guard before the first digest write")
