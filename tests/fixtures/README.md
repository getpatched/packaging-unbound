# DNSSEC compatibility fixture

GetPatched authored `dnssec.zone` for the Focal smoke test under the [MIT license](../../LICENSE). It uses reserved example names and documentation addresses. Each test generates fresh signing keys and signs a temporary copy. Only that copy is changed.

Both stock and patched resolvers should pass. This fixture checks compatibility with ordinary signed data. It cannot establish an advisory-specific runtime fix.
