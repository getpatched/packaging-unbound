#!/usr/bin/env bash
set -euo pipefail

for python in python2 python3; do
    "$python" -E - <<'PY'
import unbound

ctx = unbound.ub_ctx()
assert ctx.zone_add("local.test.", "static") == 0
assert ctx.data_add("ok.local.test. 30 IN A 192.0.2.7") == 0
status, result = ctx.resolve("ok.local.test.", unbound.RR_TYPE_A, unbound.RR_CLASS_IN)
assert status == 0 and result.havedata
assert list(result.data.address_list) == ["192.0.2.7"]
PY
done
