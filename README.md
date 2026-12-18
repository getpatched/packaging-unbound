# GetPatched / unbound

Validating, recursive, caching DNS resolver.

[Upstream](https://github.com/NLnetLabs/unbound) · [Manifest](package-manifest.json) · [Package CI](https://github.com/getpatched/packaging-unbound/actions/workflows/package-ci.yml)

**Candidate under review** · CVE-2026-81642. No release requested. See [patch metadata](patches/metadata.json).

Source, patches, recipes and build instructions are public throughout. Anyone can build from source under the applicable licenses. For approved releases, sponsors get the official GetPatched binaries first. The 168-hour window starts when the sponsor packages are available. The release service automatically promotes the same binaries on the first successful scheduled check after that window, subject to release holds. See the [early binary terms](LICENSES/GETPATCHED-EARLY-ACCESS-1.2.md).

| Userspace | Vendor source | Binaries | Maintained branch | Test |
| --- | --- | --- | --- | --- |
| [ubuntu-focal-amd64](targets/ubuntu/focal-amd64.json) | 1.9.4-2ubuntu1.11 | libunbound-dev, libunbound8, python-unbound, python3-unbound, unbound, unbound-anchor, unbound-host | getpatched/focal | [Smoke](ci/ubuntu-focal-amd64/smoke.sh) · [Compatibility](ci/ubuntu-focal-amd64/compatibility.sh) |

The linked target files pin archive inputs and checksums. Container tests share the runner kernel.
There is no kernel support claim. Check the CI logs for distribution tests, extra upstream suites,
installed-package checks, signed source retrieval and paired scan evidence.

See the [maintainer handbook](https://github.com/getpatched/docs) before adding patches or requesting publication.
[MIT](LICENSE) covers GetPatched contributions. Preserve [third-party notices](LICENSES/).
