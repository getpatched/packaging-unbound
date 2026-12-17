"""Run in a disposable directory with the four public checkouts used by template CI."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from create import HERE, PLATFORM, TOOLING, TAP_TOOLING


def check(lab):
    sys.path.insert(0, str(lab / "directory/scripts"))
    from recipe_directory import generate
    from recipe_handoff import BASELINE_TOOLING as accepted

    workflow = (HERE / "package-ci.yml").read_text()
    assert "  schedule:\n    - cron: '23 5 * * 2'" in workflow
    assert "  package:\n    if: ${{ !inputs.drift && !(github.event_name == 'push' && github.event.deleted) }}" in workflow
    assert "  drift:\n    if: github.event_name == 'schedule' || inputs.drift" in workflow
    assert accepted == TOOLING and workflow.count("package-ci.yml@" + TOOLING) == 2
    assert workflow.count("tooling_ref: " + TOOLING) == 2
    assert "paired_scan: true" in workflow and "contents: read" in workflow
    assert "secrets:" not in workflow and "write" not in workflow
    assert PLATFORM in (lab / "tooling/.github/workflows/package-ci.yml").read_text()
    assert (HERE.parent / ".getpatched-template").read_bytes() == b"getpatched/packaging-template/v1\n"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        inputs = root / "inputs"
        shutil.copytree(HERE / "example", inputs)
        notices = lab / "recipe/LICENSES"
        shutil.copyfile(notices / "ubuntu-source-copyright", inputs / "source-copyright")
        shutil.copyfile(notices / "upstream-COPYING", inputs / "upstream-COPYING")
        output = root / "packaging-libgit2"
        spec = inputs / "recipe.json"
        original = spec.read_text()
        for target in json.loads(original)["targets"]:
            path = "targets/ubuntu/" + target["base"]["codename"] + "-amd64.json"
            known = json.loads((lab / "recipe" / path).read_text())
            assert all(known[k] == v for k, v in target.items())
        command = [sys.executable, "-IB", HERE / "create.py", "--inputs", inputs,
                   "--platform", lab / "platform", "--tooling", lab / "tooling", "--output", output]

        def reject(reason):
            result = subprocess.run(command, capture_output=True, text=True)
            assert result.returncode and reason in result.stderr, result.stderr
            assert not output.exists()

        for field, value, reason in [
            ("releaseAccess", {}, "Only baseline"),
            ("patches", ["unexpected"], "Only baseline"),
            ("id", "ubuntu-unknown-amd64", "Unknown or duplicate"),
            ("id", "ubuntu-focal-amd64", "Unknown or duplicate"),
        ]:
            data = json.loads(original)
            data["targets"][1][field] = value
            spec.write_text(json.dumps(data))
            reject(reason)
        for field in ("publication", "publishedAt"):
            data = json.loads(original)
            data["targets"][0]["source"][field] = "invalid"
            spec.write_text(json.dumps(data))
            reject("is not a")
        spec.write_text(original.replace('"sha256": "', '"sha256": "bad'))
        reject("does not match")
        spec.write_text(original.replace('"release": "20.04"', '"release": "12"'))
        reject("Target identity")
        spec.write_text(original)
        smoke = inputs / "ci/ubuntu-jammy-amd64/smoke.sh"
        for filename, reason in (("compatibility.sh", "Missing compatibility.sh"),
                                 ("native-tests.json", "exactly one upstream")):
            path = smoke.with_name(filename)
            original_file = path.read_bytes()
            path.unlink()
            reject(reason)
            path.write_bytes(original_file)
        smoke.with_name("native-tests.json").write_text('{"format":"ctest","minimum":0}')
        reject("positive minimum")
        smoke.with_name("native-tests.json").write_bytes(original_file)
        smoke.with_name("upstream.sh").write_text("true")
        reject("exactly one upstream")
        smoke.with_name("upstream.sh").unlink()
        smoke.unlink()
        reject("Missing smoke.sh")
        smoke.symlink_to(HERE / "example/ci/ubuntu-jammy-amd64/smoke.sh")
        reject("regular file")
        smoke.unlink()
        shutil.copyfile(HERE / "example/ci/ubuntu-jammy-amd64/smoke.sh", smoke)
        profiles = smoke.with_name("test-matrix.json")
        coverage = smoke.with_name("coverage.sh")
        for path in (coverage, profiles):
            saved = path.read_bytes()
            path.unlink()
            reject("Pair test-matrix.json and coverage.sh")
            path.write_bytes(saved)
        # Exercise the example's registration check with a list-only command.
        guard = coverage.read_text().split(" | python3 -c '\n", 1)[1].split("\n'\n", 1)[0]
        listing = {"tests": [dict(name="invasive", command=[str(Path.cwd() / "libgit2_clar"), "-l"])]}
        negative = subprocess.run([sys.executable, "-I", "-c", guard], input=json.dumps(listing),
                                  capture_output=True, text=True)
        assert negative.returncode and "Expected the upstream invasive Clar suite" in negative.stderr
        saved = profiles.read_bytes()
        profiles.write_text('{"schemaVersion":1,"profiles":[]}')
        reject("Expected test matrix")
        profiles.write_bytes(saved)
        for script in inputs.glob("ci/*/*.sh"):
            subprocess.run(["bash", "-n", script], check=True)

        # Exercise the optional sibling module import in recipe_ci without any downloads.
        assets = smoke.with_name("test-assets.json")
        asset = dict(name="fixture.dat", url="https://download.gnome.org/fixture.dat",
                     bytes=4, sha256="a" * 64)
        assets.write_text(json.dumps(dict(schemaVersion=1, assets=[asset])))
        matrix = subprocess.check_output(command, text=True).splitlines()[0]
        assert (output / "ci/ubuntu-jammy-amd64/test-assets.json").read_bytes() == assets.read_bytes()
        for path in (profiles, coverage):
            assert (output / "ci/ubuntu-jammy-amd64" / path.name).read_bytes() == path.read_bytes()
        assert "ci/ubuntu-jammy-amd64/test-matrix.json" in (output / "README.md").read_text()
        expected = ["ubuntu-focal-amd64", "ubuntu-jammy-amd64"]
        assert [x["target"] for x in json.loads(matrix)["include"]] == expected
        assert not (output / "requests").exists() and not (output / ".starter").exists()
        assert (output / ".github/workflows/package-ci.yml").read_text() == workflow
        assert subprocess.run(command, capture_output=True).returncode
        for target in expected:
            for name in ("smoke.sh", "compatibility.sh", "native-tests.json"):
                assert (output / "ci" / target / name).read_bytes() == (inputs / "ci" / target / name).read_bytes()
            assert "releaseAccess" not in json.loads((output / "targets/ubuntu" / (target[7:] + ".json")).read_text())

        tap = smoke.with_name("inherited-tap.json")
        tap.write_text("[]")
        alternate = root / "tap" / output.name
        alternate.parent.mkdir()
        subprocess.run([*command[:-1], alternate], check=True, capture_output=True)
        assert (alternate / "ci/ubuntu-jammy-amd64/inherited-tap.json").read_bytes() == tap.read_bytes()
        expected_caller = workflow.replace(TOOLING, TAP_TOOLING).replace("  contents: read", '  contents: read\n  pull-requests: read\n  statuses: read')
        assert (alternate / ".github/workflows/package-ci.yml").read_text() == expected_caller
        shutil.rmtree(alternate.parent)

        def git(*args):
            subprocess.run(["git", "-C", output, *args], check=True)

        git("init", "-q", "-b", "main")
        git("add", ".")
        git("-c", "user.name=Template", "-c", "user.email=template@example.invalid",
            "commit", "-q", "--no-gpg-sign", "-m", "Check public inventory")
        rows = json.loads(generate(root, "packaging-template main\npackaging-libgit2 main", False))
        assert [row["target"] for row in rows] == expected
        assert all(row["state"] == "baseline" and not row["patches"] for row in rows)
        print("Validated both template targets, workflow pins, rejection cases and catalogue rows")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
