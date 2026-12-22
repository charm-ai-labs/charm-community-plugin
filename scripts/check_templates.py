"""Parse starter metadata without executing contributor-provided code."""

import json
import re
from pathlib import Path, PurePosixPath

import yaml


def check(path):
    template = json.loads(path.read_text(encoding="utf-8"))
    files = {}
    for entry in template["files"]:
        key = entry["path"]
        relative = PurePosixPath(key)
        if not key or relative.is_absolute() or ".." in relative.parts or key != str(relative) or key in files:
            raise ValueError(f"{path}: invalid or duplicate template file")
        files[key] = entry["content"]
    data = yaml.safe_load(files["charm.yaml"])
    if data.get("id") or not re.fullmatch(r"0\.4(?:\.\d+)?", str(data["version"])):
        raise ValueError(f"{path}: use the supported manifest format and omit the Agent ID")
    if not re.fullmatch(r"\d+\.\d+\.\d+", data["persona"]["version"]):
        raise ValueError(f"{path}: use a numeric Agent version")
    for key in ("input", "output"):
        if not isinstance(data["interface"][key], dict):
            raise ValueError(f"{path}: expected interface.{key}")
    inputs = data["interface"]["input"]
    if set(inputs.get("required", [])) - inputs.get("properties", {}).keys():
        raise ValueError(f"{path}: required input missing from properties")
    if "environment_variables" in data["runtime"] or "mode" in data["runtime"]:
        raise ValueError(f"{path}: use adapter.environment_variables and lifecycle")
    notes = data.get("release_notes", "")
    if not isinstance(notes, str) or len(notes) > 4000 or "\x00" in notes:
        raise ValueError(f"{path}: invalid release notes")
    print(f"Validated {path.name}")


def check_registry(category):
    """A preview must ship the same starters and adapters that reviewers approved."""
    root = Path(category)
    entries = json.loads((root / "registry.json").read_text(encoding="utf-8"))[category]
    sources = [json.loads(path.read_text(encoding="utf-8"))
               for path in (root / "manifests").glob("*.json") if path.name != "_example.json"]
    expected = {item["id"]: item for item in sources}
    if (len(expected) != len(sources) or len(entries) != len(sources)
            or {item["id"]: item for item in entries} != expected):
        raise ValueError(f"Rebuild {category}/registry.json from its manifests before release")


if __name__ == "__main__":
    for source in sorted(Path("templates/manifests").glob("*.json")):
        check(source)
    for category in ("templates", "adapters"):
        check_registry(category)
