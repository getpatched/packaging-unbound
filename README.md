# GetPatched / unbound

Validating, recursive, caching DNS resolver.

[Upstream](https://github.com/NLnetLabs/unbound) · [Manifest](package-manifest.json) · [Package CI](https://github.com/getpatched/packaging-unbound/actions/workflows/package-ci.yml)

**CI baseline** · No security fix selected or release requested. See [patch metadata](patches/metadata.json).

| Userspace | Vendor source | Binaries | Maintained branch | Test |
| --- | --- | --- | --- | --- |
| [ubuntu-focal-amd64](targets/ubuntu/focal-amd64.json) | 1.9.4-2ubuntu1.11 | libunbound-dev, libunbound8, python-unbound, python3-unbound, unbound, unbound-anchor, unbound-host | getpatched/focal | [Smoke](ci/ubuntu-focal-amd64/smoke.sh) · [Compatibility](ci/ubuntu-focal-amd64/compatibility.sh) |

The linked target files pin archive inputs and checksums. Container tests share the runner kernel.
There is no kernel support claim. Check the CI logs for distribution tests, extra upstream suites,
installed-package checks, signed source retrieval and paired scan evidence.

See the [maintainer handbook](https://github.com/getpatched/docs) before adding patches or requesting publication.
[MIT](LICENSE) covers GetPatched contributions. Preserve [third-party notices](LICENSES/).
