#!/usr/bin/env bash
# One CTest registration, containing the upstream invasive Clar suite.
set -euo pipefail
[[ "$1" == invasive ]]
printf 'case\tinvasive\n' >"$2"
debian/rules override_dh_auto_configure
debian/rules override_dh_auto_build
cd build-debian-release
mkdir -p tmp
grep -Fx 'BUILD_CLAR:BOOL=ON' CMakeCache.txt
test -x ./libgit2_clar
ctest --show-only=json-v1 -R '^invasive$' | python3 -c '
from pathlib import Path
import json, sys
tests = json.load(sys.stdin)["tests"]
command = [str(Path.cwd() / "libgit2_clar"), "-v", "-score::ftruncate", "-sfilter::stream::bigfile",
           "-sodb::largefiles", "-siterator::workdir::filesystem_gunk", "-srepo::init",
           "-srepo::init::at_filesystem_root"]
if len(tests) != 1 or tests[0]["name"] != "invasive" or tests[0]["command"] != command:
    sys.exit("Expected the upstream invasive Clar suite")
'
if ctest --no-tests=error --output-on-failure -R '^invasive$' --output-junit /reports/clar.xml; then
  python3 - /reports/clar.xml <<'PY'
import sys
import xml.etree.ElementTree as ET
cases = ET.parse(sys.argv[1]).findall(".//testcase")
if (len(cases) != 1 or cases[0].get("name") != "invasive" or cases[0].get("status") != "run"
        or any(child.tag in ("failure", "skipped", "error") for child in cases[0])):
    sys.exit("Missing, skipped or failed invasive suite")
PY
  printf 'pass\tinvasive\n' >>"$2"
else
  printf 'fail\tinvasive\tctest\n' >>"$2"
  exit 1
fi
