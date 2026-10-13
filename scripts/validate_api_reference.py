"""Check exported endpoint coverage and syntax of Postman scripts offline."""
import json
import subprocess
from pathlib import Path

from src.main import app


def main():
    root = Path(__file__).resolve().parents[1] / "docs" / "api"
    collection = json.loads((root / "Recruit_Studio.postman_collection.json").read_text(encoding="utf-8"))
    spec = json.loads((root / "openapi.json").read_text(encoding="utf-8"))
    assert spec == app.openapi(), "OpenAPI snapshot is stale"
    expected = {(m.upper(), p) for p, ops in spec["paths"].items() for m in ops if m in {"get", "post", "put", "patch", "delete"}}
    actual = {tuple(x["name"].split(" ", 1)) for x in collection["item"][2]["item"]}
    assert actual == expected
    environment = json.loads((root / "Recruit_Studio.local.postman_environment.json").read_text(encoding="utf-8"))
    secrets = {v["key"]: v["value"] for v in environment["values"] if v["type"] == "secret"}
    assert secrets == {"login_password": "", "session_token": ""}, "Secrets must stay blank in exported environment"
    assert collection["item"][0]["item"][0]["request"]["url"]["raw"].endswith("/api/v1/auth/login")
    scripts = []

    def walk(item):
        for event in item.get("event", []):
            scripts.append("\n".join(event["script"]["exec"]))
        for child in item.get("item", []):
            walk(child)

    walk(collection)
    code = "const scripts = " + json.dumps(scripts) + "; scripts.forEach(s => new Function(s)); console.log('Valid JavaScript scripts:', scripts.length);"
    subprocess.run(["node", "-"], input=code, text=True, encoding="utf-8", check=True)
    print(f"Validated {len(expected)} endpoints, JSON artifacts, blank token and script syntax.")


if __name__ == "__main__":
    main()
