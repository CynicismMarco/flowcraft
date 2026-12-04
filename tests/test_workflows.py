import json
import re
from pathlib import Path

WORKFLOW_DIR = Path(__file__).resolve().parents[1] / "workflows"

_FORBIDDEN_PATTERNS = (
    re.compile(r"\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"),
    re.compile(r"\b192\.168\.\d{1,3}\.\d{1,3}\b"),
    re.compile(r"\b172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}\b"),
    re.compile(r"(?i)password\s*[:=]"),
    re.compile(r"(?i)api[_-]?key\s*[:=]"),
)


def test_workflow_templates_are_structurally_valid():
    files = sorted(WORKFLOW_DIR.glob("*.json"))
    assert len(files) >= 3

    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["name"]
        nodes = data["nodes"]
        names = {node["name"] for node in nodes}
        assert len(names) == len(nodes)

        for node in nodes:
            assert node["type"].startswith("n8n-nodes-base.")
            assert isinstance(node["parameters"], dict)
            assert isinstance(node["position"], list)

        for source, outputs in data["connections"].items():
            assert source in names
            for output in outputs.get("main", []):
                for target in output:
                    assert target["node"] in names


def test_workflow_templates_contain_no_internal_traces():
    for path in WORKFLOW_DIR.glob("*.json"):
        text = path.read_text(encoding="utf-8")
        for pattern in _FORBIDDEN_PATTERNS:
            assert not pattern.search(text), f"{pattern.pattern} found in {path.name}"
