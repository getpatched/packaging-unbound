"""Generate one build-only package tree using checked-out GetPatched validators."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker, ValidationError

HERE = Path(__file__).resolve().parent
TOOLING = "20dc96a00b1464032d004d745e774549a4730728"
PLATFORM = "21ee0cf10d18bb76e92d982d4d173459a2031b7a"
TAP_TOOLING = "bca95b20100c49590c046240ee490f05684b2bad"
HOOKS = {"inherited-tap.json", "smoke.sh", "smoke-dependencies.txt", "compatibility.sh",
         "compatibility-dependencies.txt", "autopkgtest.sh", "dependencies.txt",
         "upstream-tests.json", "upstream.sh", "native-tests.json", "test-assets.json",
         "baseline-versions.json", "archive-snapshots.json", "build-user.txt",
         "test-matrix.json", "coverage.sh"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checkout(path, pin):
    def git(*args):
        return subprocess.check_output(["git", "-C", path, *args], text=True).strip()
    require(git("rev-parse", "HEAD") == pin and not git("status", "--porcelain"),
            f"Use a clean trusted checkout at {pin} for {path}")


def copy_file(source, dest):
    require(source.is_file() and not source.is_symlink() and source.read_bytes().strip(),
            f"Expected nonempty regular file {source}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "Duplicate JSON field")
    return dict(pairs)


def render(inputs, out, platform, tooling):
    formats = FormatChecker(formats=["uri", "date-time"])

    def write(path, schema, value):
        definition = json.loads((platform / f"schemas/{schema}.schema.json").read_text())
        Draft202012Validator(definition, format_checker=formats).validate(value)
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        (out / path).write_text(json.dumps(value, indent=2) + "\n")

    data = json.loads((inputs / "recipe.json").read_text(), object_pairs_hook=unique)
    targets = data.pop("targets")
    require(set(data) == {"source", "description", "upstreamProject", "upstreamRepository"}
            and all(isinstance(s, str) and s.strip() for s in data.values()), "Invalid package fields")
    name = data["source"]
    require(re.fullmatch(r"[a-z0-9][a-z0-9.-]+", name) and name != "template",
            "Use a GitHub-compatible source name other than template")
    url = urlsplit(data["upstreamRepository"])
    require(url.scheme == "https" and url.hostname and url.username is None, "Use a public HTTPS upstream")
    require(isinstance(targets, list) and targets, "Supply at least one target")
    require(not (inputs / "ci").is_symlink(), "Use a real ci directory")
    profiles = json.loads((platform / "packages.json").read_text())["targets"]
    refs, rows, ids = [], [], set()
    for target in targets:
        require(set(target) == {"id", "base", "source", "binaryPackages", "changelog"},
                "Only baseline target inputs are allowed")
        key = target["id"]
        require(key in profiles and key not in ids, f"Unknown or duplicate target {key}")
        ids.add(key)
        profile = profiles[key]
        path = f'targets/{profile["distribution"].lower()}/{profile["codename"]}-{profile["architecture"]}.json'
        version = target["source"]["version"]
        require(target["changelog"]["distribution"] == profile["codename"], "Wrong changelog suite")
        write(path, "package-target", dict(target, schemaVersion=2, supportedSourceVersions=[version],
              packageVersion=version + "+getpatched1", releaseSerial=1, patches=[], status="ci-baseline"))
        refs.append({"id": key, "file": path})
        rows.append(f'| [{key}]({path}) | {version} | {", ".join(target["binaryPackages"])} | '
                    f'{profile["sourceBranch"]} | [Smoke](ci/{key}/smoke.sh) · [Compatibility](ci/{key}/compatibility.sh) |')
        folder = inputs / "ci" / key
        require(not folder.is_symlink(), "Use a real target directory")
        files = {f.name for f in folder.iterdir()}
        require("smoke.sh" in files and files <= HOOKS, f"Missing smoke.sh or unknown hook for {key}")
        require("compatibility.sh" in files, f"Missing compatibility.sh for {key}")
        require(len(files & {"native-tests.json", "upstream-tests.json", "upstream.sh"}) == 1,
                f"Choose exactly one upstream evidence source for {key}")
        require(("test-matrix.json" in files) == ("coverage.sh" in files),
                f"Pair test-matrix.json and coverage.sh for {key}")
        if "test-matrix.json" in files:
            rows[-1] = rows[-1][:-1] + f"· [Source comparisons](ci/{key}/test-matrix.json) |"
        for file in files:
            copy_file(folder / file, out / "ci" / key / file)
    require(ids == {p.name for p in (inputs / "ci").iterdir()}, "CI folders must match the targets")

    repository = "getpatched/packaging-" + name
    write("package-manifest.json", "package-manifest", dict(
        schemaVersion=3, project=dict(name="GetPatched", repository=repository,
                                      description=f"GetPatched recipe for {name}"),
        package=dict(data, copyrightFile="LICENSES/source-copyright"),
        targets=refs, patchMetadata="patches/metadata.json",
        regressionTests=dict(fixturesDirectory="tests/fixtures", runner="getpatched/platform:verification/regression.py"),
        licensing=dict(publicContributionsSpdx="MIT", publicContributionsLicenseFile="LICENSE",
                       fileLicenses=[], earlyBinaryLicenseId=None, earlyBinaryTermsFile=None,
                       upstreamCopyrightFile="LICENSES/upstream-COPYING", upstreamLicenses="preserve")))
    write("patches/metadata.json", "patch-metadata", dict(schemaVersion=3, status="ci-baseline", patches=[]))
    for file in ("source-copyright", "upstream-COPYING"):
        copy_file(inputs / file, out / "LICENSES" / file)
    for file in ("LICENSE", "SECURITY.md"):
        copy_file(HERE.parent / file, out / file)
    copy_file(HERE / "package-ci.yml", out / ".github/workflows/package-ci.yml")
    if any((out / "ci").glob("*/inherited-tap.json")):
        caller = out / ".github/workflows/package-ci.yml"
        workflow = caller.read_text()
        require(workflow.count(TOOLING) == 4, "Expected matching baseline workflow and tooling pins")
        require(workflow.count("  contents: read") == 1, "Expected read-only baseline permissions")
        workflow = workflow.replace("  contents: read", '  contents: read\n  pull-requests: read\n  statuses: read')
        caller.write_text(workflow.replace(TOOLING, TAP_TOOLING))
    (out / "tests/fixtures").mkdir(parents=True)
    (out / "tests/fixtures/README.md").write_text(
        "Add redistributable regression fixtures with provenance, license and hash. "
        "See [testing](https://github.com/getpatched/docs/blob/main/guides/testing.md).\n")
    (out / "README.md").write_text(f"""# GetPatched / {name}

{data['description']}

[Upstream]({data['upstreamRepository']}) · [Manifest](package-manifest.json) · [Package CI](https://github.com/{repository}/actions/workflows/package-ci.yml)

**CI baseline** · No security fix selected or release requested. See [patch metadata](patches/metadata.json).

| Userspace | Vendor source | Binaries | Maintained branch | Test |
| --- | --- | --- | --- | --- |
""" + "\n".join(rows) + """

The linked target files pin archive inputs and checksums. Container tests share the runner kernel.
There is no kernel support claim. Check the CI logs for distribution tests, extra upstream suites,
installed-package checks, signed source retrieval and paired scan evidence.

See the [maintainer handbook](https://github.com/getpatched/docs) before adding patches or requesting publication.
[MIT](LICENSE) covers GetPatched contributions. Preserve [third-party notices](LICENSES/).
""")
    # recipe_ci imports test_assets from the pinned tooling directory when requested.
    subprocess.run([sys.executable, "-EBs", tooling / "scripts/recipe_ci.py", "--platform", platform,
                    "--recipe", out, "--repository", repository], check=True,
                   env={k: v for k, v in os.environ.items() if k != "GITHUB_OUTPUT"})
    return repository.split("/")[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("inputs", "platform", "tooling", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    checkout(args.platform, PLATFORM)
    checkout(args.tooling, TOOLING)
    require(not args.output.exists() and not args.output.is_symlink(), "Use a new output directory")
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        tree = Path(tmp)
        name = render(args.inputs, tree, args.platform, args.tooling)
        require(args.output.name == name, f"Output must be named {name}")
        shutil.copytree(tree, args.output)
    print(f"Review the CI baseline at {args.output}")


if __name__ == "__main__":
    try:
        main()
    except (ValidationError, ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Cannot create recipe: {error}")
