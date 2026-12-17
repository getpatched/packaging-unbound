# GetPatched package template

Start one public `getpatched/packaging-<source>` repository per Debian source package.
[Use this template](https://github.com/getpatched/packaging-template/generate) · [Package handbook](https://github.com/getpatched/docs/blob/main/guides/packages.md) · [Report privately](https://github.com/getpatched/platform/security/advisories/new)

The starter creates a **CI-only baseline**. Each target has a pinned source, a distribution profile, a list of binaries and required installed smoke and compatibility tests, and an upstream evidence source. One small [caller](https://github.com/getpatched/packaging-template/blob/main/.starter/package-ci.yml) delegates builds, test APT signing, source retrieval, installation and paired scans to [GetPatched Actions](https://github.com/getpatched/actions). A separate weekly drift check covers the default branch. The starter has no release request, signing credentials or publication step.

For upstream data used during the native build, see [pinned test fixtures](https://github.com/getpatched/docs/blob/main/guides/testing.md#supply-test-data-before-the-build). Keep release handoff pins aligned with Platform when a baseline becomes a release candidate.

## Try it locally

Use Git, Bash and Python 3.11+ in an empty directory. First follow [step 1 of the handbook lab](https://github.com/getpatched/docs/blob/main/guides/setup.md#1-check-out-the-three-inputs) to get the trusted `tooling`, `platform` and `recipe` checkouts. Run the following from `getpatched-lab`. Keep these detached checkouts clean. Only use trusted copies as the generator runs their Python code.

```bash
set -eu
git clone https://github.com/getpatched/packaging-template.git starter
git -C tooling fetch origin 20dc96a00b1464032d004d745e774549a4730728
git -C tooling switch --detach 20dc96a00b1464032d004d745e774549a4730728
python3 -m venv .venv
.venv/bin/python -m pip install -r starter/.starter/requirements.txt
cp -R starter/.starter/example inputs
cp recipe/LICENSES/ubuntu-source-copyright inputs/source-copyright
cp recipe/LICENSES/upstream-COPYING inputs/upstream-COPYING
mkdir ready
.venv/bin/python -IB starter/.starter/create.py --inputs inputs \
  --platform platform --tooling tooling --output ready/packaging-libgit2
```

Expect `ubuntu-focal-amd64` and `ubuntu-jammy-amd64`. Inspect `ready/packaging-libgit2`. The [example](https://github.com/getpatched/packaging-template/blob/main/.starter/example/recipe.json) uses [these historical source records](https://github.com/getpatched/packaging-libgit2/tree/dc0f86e4fd044a9436ae8b196a42fd18acab562f) to exercise generation. **Do not publish the example or use it to replace the maintained package.** Validation checks structure and pins. It does not download the archive, authenticate the vendor index, run a build or prove a security fix.

## Create a real package

1. [Triage the request](https://github.com/getpatched/docs/blob/main/guides/packages.md) and check for an existing source repository. Use a PR there to add a target. For a new source, select **Use this template** and create a public `getpatched/packaging-<source>` with `main` as the default. Keep the starter marker on main until the complete baseline merges. Do not create maintained branches yet. The catalogue ignores the reserved template and new marked copies without manifests or separate maintained branches.
2. Repeat the lab setup with a fresh workspace, cloning the new repository as `starter` instead. Prepare `inputs` **outside the clone**. Replace all example data and tests with reviewed package inputs. Keep private data, archive payloads and credentials out of the repository.
3. Run the generation command above with `ready/packaging-<source>` as the output. Use a new destination each time. The generator validates against the pinned Platform schemas and shared recipe validator. GitHub-compatible source names are required. The name `template` is reserved.
4. In a clean, newly cloned copy only, replace the tracked starter files on a branch. Set `source_name` to the real source. The root license and private reporting instructions remain in place.

```bash
set -eu
: "${source_name:?Set source_name to the source package name}"
test -f "ready/packaging-$source_name/package-manifest.json"
cd starter
test -z "$(git status --porcelain)"
test "$(git remote get-url origin)" = "https://github.com/getpatched/packaging-$source_name.git"
git switch -c setup/ci-baseline
git rm -r .starter .getpatched-template .github/README.md .github/workflows/template.yml
cp -R "../ready/packaging-$source_name/." .
git add .github/workflows/package-ci.yml README.md LICENSES ci package-manifest.json patches targets tests
git diff --cached --stat
git diff --cached --check -- . ':(exclude)LICENSES/**'
```

5. Inspect the complete staged diff, especially notices, source pins and executable hooks. Push the branch and open a PR. Check the actual Package CI jobs for every target. A skipped template check proves nothing about the package. Require independent review, a successful `package / Package CI` result and branch protections as described in [the handbook](https://github.com/getpatched/docs/blob/main/guides/packages.md#5-wire-up-ci-and-review). After merge, create the maintained branches from the complete tree and verify their push runs and catalogue rows.

## Input reference

| Path under `inputs/` | Required contents |
| --- | --- |
| `recipe.json` | Source name, description, upstream project, public HTTPS repository and one entry per target. Use [the example](https://github.com/getpatched/packaging-template/blob/main/.starter/example/recipe.json) for exact keys. |
| `targets[]` inside that file | `id`, `base`, `source`, `binaryPackages` and `changelog`. Match the [pinned profiles](https://github.com/getpatched/platform/blob/21ee0cf10d18bb76e92d982d4d173459a2031b7a/packages.json). Authenticate each source version, descriptor and archive against the signed distribution index. Record uploader verification separately. |
| `source-copyright` and `upstream-COPYING` | Exact redistributable notices covering every selected target. Preserve additional license texts and attribution in the generated tree as needed. |
| `ci/<target-id>/smoke.sh` | A Bash test of ordinary installed behavior that fails on incorrect output. Include `smoke-dependencies.txt` as needed. |
| `ci/<target-id>/compatibility.sh` | Check a distinct API, consumer or format against installed binaries. The example compiles a C client and checks a Git object round trip. Add `compatibility-dependencies.txt` as needed. |
| Upstream evidence in each CI folder | Choose exactly one of `native-tests.json` (reviewed native minimum), `upstream-tests.json` (one positive harness result per test command, mark setup with `"setup": true`) or `upstream.sh` (must write passing JUnit). See the [required evidence contract](https://github.com/getpatched/actions#required-test-evidence). |
| Optional `ci/<target-id>/` files | Distro hooks must write passing `/reports/autopkgtest-summary.txt` rows. Include dependencies, compatibility checks, distro tests and snapshot overrides per [testing](https://github.com/getpatched/docs/blob/main/guides/testing.md). Review every hook. Place any shared helpers directly in the generated recipe. |

The initial tree pins one vendor version per target and uses `+getpatched1`. Record kernel constraints and native evidence separately. A container establishes userspace coverage only. Keep the generated README current as the recipe evolves.

For inherited native Perl TAP skips or TODOs, follow the [stock control and review procedure](https://github.com/getpatched/actions/blob/bca95b20100c49590c046240ee490f05684b2bad/INHERITED-TAP.md). Store the exact pending inventory only in `ci/<target-id>/inherited-tap.json` in the owning package repository. Keep raw logs private. Check the actual Package CI workflow and tooling pins support package-local review. A new patch set or changed build inputs need new evidence. Never add a package exception to shared Actions, copy approval fields or dismiss new failures.

Use the package PR to main as the review URL. Either a different eligible human or a fresh independent agent can review inherited TAP exceptions. For an agent review, use a new context without implementation history, credentials or write tools. Give the reviewer the task, exact package commit, locked inputs, original private stock bundle and reproducible comparison. Require an explicit verdict on the evidence, coverage gaps and exact head. The implementing agent cannot approve its own work.

Grant only read access to contents, pull requests and commit statuses in the package caller. Keep the runner token out of containers. For a proposed agent review use `agent:codex`, `agent:claude` or `agent:gemini` in `reviewedBy`, the UTC review date and expiry within 90 days. Only the trusted supervisor may record a successful GitHub status after independent acceptance using the linked procedure. CI checks the operator account and exact commit. The operator verifies independence and retains the private review. Repeat for every changed head. Only a stacked PR that adds or changes the policy file can receive its own verdict. Review unchanged-policy work on the parent. Always review the parent separately after integration. Rerun Package CI. Keep blocked work in draft. A baseline decision never approves a patched candidate, merge or publication.

Generation checks use the standard starter checkouts above. When a target supplies `inherited-tap.json`, the generated caller selects a different Actions revision. Before adoption use a second clean tooling checkout at the generated caller’s exact `tooling_ref` and a second Platform checkout at the commit in that tooling’s Package CI workflow. Repeat recipe validation for each target with those checkouts and require full Package CI. Starter validation alone does not verify TAP approval.

## From baseline to a reviewed fix

After the first complete recipe merges, check the [daily maintenance report](https://github.com/getpatched/platform/blob/main/docs/maintenance.md).
Platform discovers public recipes automatically. Propose a reviewed entry in
`maintenance-upstreams.json` for a new source or release series, including
the upstream feed, accepted tag format and starting references. A missing
mapping is an investigation item. Keep the template marker until the
complete recipe is ready and never add issue-writing credentials here.

Follow [patches](https://github.com/getpatched/docs/blob/main/guides/patches.md) for scope, hashes, notices and fixture evidence. Change metadata and target states together, select the patch, update the changelog and serial, and verify baseline reproduction and patched behavior. Unapproved skips and ignored failures block CI. Use package-local records for inherited native Perl TAP. Existing shared skip records apply only to their separate supported cases. Platform must verify every enrolled CVE against installed baseline and patched packages before staging. Review access policy and Platform enrollment separately. Only eligible maintained-branch builds can enter the [package-owned verification queue](https://github.com/getpatched/docs/blob/main/guides/releases.md). Never copy another package's request.

## Maintain the template

[Template CI](https://github.com/getpatched/packaging-template/blob/main/.github/workflows/template.yml) tests generation, invalid inputs, pins and catalogue discovery using temporary Git trees. To reproduce these generation checks, add a fourth checkout named `directory` at the Platform directory commit shown in that workflow and run `.venv/bin/python -B starter/.starter/check.py .` in the lab. To reproduce the separate Jammy build, use a disposable Linux amd64 runner with Docker and run the final workflow step with its checkout paths and a fresh `RUNNER_TEMP` containing the virtual environment at `venv`. Update the caller, generator, test checkouts and handbook together when trusted pins change. Existing repositories keep their own reviewed pins.

[MIT](https://github.com/getpatched/packaging-template/blob/main/LICENSE) covers GetPatched contributions. Original packages keep their own licenses.

### Compare baseline and patched source tests

The [Jammy example](../.starter/example/ci/ubuntu-jammy-amd64/test-matrix.json) tracks one CTest registration
for the upstream invasive Clar suite. It counts that registration once, without claiming individual Clar case coverage.
Adapt the paired `test-matrix.json` and `coverage.sh` files to each package. Declare the expected test IDs
before the harness runs and verify the configured features. Follow the [shared result format](https://github.com/getpatched/actions/blob/20dc96a00b1464032d004d745e774549a4730728/README.md#supplemental-source-comparisons).
The profile supplements the required upstream, installed and compatibility checks. A missing case, nonpass or
failed command blocks CI. The weekly default-branch schedule runs both the pinned checks and signed-index drift.
Scheduled evidence cannot authorize a release. The starter tooling pin is for new baselines only.
