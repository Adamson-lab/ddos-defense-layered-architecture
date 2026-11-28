import json
from pathlib import Path
import sys


def run_doctor(root: Path) -> int:
    failures: list[str] = []
    cfg_path = root / "config" / "ddos_defaults.json"
    schema_path = root / "schema" / "ddos_rule.schema.json"
    rule_dir = root / "rule-profiles"

    if not cfg_path.exists():
        failures.append("x missing config/ddos_defaults.json")
    else:
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if cfg.get("allowed_tiers") != [
                "edge-anycast",
                "l3-l4-volumetric",
                "l7-waf",
                "origin-shield",
            ]:
                failures.append("x allowed_tiers mismatch in config/ddos_defaults.json")
        except Exception as exc:
            failures.append(f"x invalid json in config/ddos_defaults.json: {exc}")

    if not schema_path.exists():
        failures.append("x missing schema/ddos_rule.schema.json")
    else:
        try:
            json.loads(schema_path.read_text(encoding="utf-8"))
        except Exception as exc:
            failures.append(f"x invalid json in schema/ddos_rule.schema.json: {exc}")

    rules = sorted(rule_dir.glob("*.yaml")) if rule_dir.exists() else []
    if not rules:
        failures.append("x no YAML files found in rule-profiles/")

    if failures:
        for f in failures:
            print(f)
        return 1

    print(f"ok ddos config, schema, and {len(rules)} rule profiles verified")
    return 0


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[1]
    sys.exit(run_doctor(repo_root))
