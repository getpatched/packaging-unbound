#!/usr/bin/env bash
set -euo pipefail
if [[ -f Makefile ]]; then make clean; fi
python3 -I /recipe/ci/ubuntu-focal-amd64/check_guard.py
export PYTHON_VERSION=3.8
dh_auto_configure -- --disable-rpath --with-pidfile=/run/unbound.pid --with-rootkey-file=/var/lib/unbound/root.key --with-libevent --with-pythonmodule --enable-subnet --enable-dnstap --enable-systemd --with-chroot-dir="" --with-dnstap-socket-path=/run/dnstap.sock --libdir=/usr/lib
log=$(mktemp)
trap 'rm -f "$log"' EXIT
make -j4 test 2>&1 | tee "$log"

# Count successful replay files, not log lines or synthetic test cases.
python3 - "$log" <<'PY'
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

log = Path(sys.argv[1]).read_text(errors="replace")
expected = set(Path("testdata").glob("*.rpl"))
passed = {Path(p) for p in re.findall(r"^(\./testdata/\S+\.rpl) OK$", log, re.M)}
if not expected or expected != passed:
    sys.exit("Incomplete replay suite: " + str(expected ^ passed))
for pattern in (r"^[1-9]\d* checks ok\.$", r"^selftest successful \([1-9]\d* checks\)\.$", r"^test OK$"):
    if not re.search(pattern, log, re.M):
        sys.exit("Missing native success marker " + pattern)
suite = ET.Element("testsuite", name="unbound", tests=str(len(expected) + 2), failures="0", errors="0")
for name in ["unit", "selftest"] + sorted(str(p) for p in passed):
    ET.SubElement(suite, "testcase", classname="unbound", name=name)
ET.ElementTree(suite).write("/reports/upstream-junit.xml", encoding="utf-8")
print("Verified {} replay cases plus unit and selftest suites".format(len(passed)))
PY
