import argparse
import csv
import json
from pathlib import Path
import sys
from typing import Any

from ledger.ddos_chain import DdosAuditLedger

ALLOWED_TIERS = {
    "edge-anycast",
    "l3-l4-volumetric",
    "l7-waf",
    "origin-shield",
}
ALLOWED_ACTIONS = {
    "SCRUB",
    "SYN_COOKIE",
    "RATE_LIMIT",
    "BLOCK_CHALLENGE",
    "ALLOW_VERIFIED",
}
REQUIRED_KEYS = {
    "rule_id",
    "defense_tier",
    "priority",
    "mitigation_action",
    "rate_limit_rps",
    "burst_multiplier",
    "syn_flood_protection",
    "waf_managed_rules",
    "origin_lock_enforced",
    "owner_team",
}


def parse_ddos_yaml(text: str) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip()
        val = v.strip().strip('"').strip("'")
        if val.lower() == "true":
            parsed[key] = True
        elif val.lower() == "false":
            parsed[key] = False
        else:
            try:
                parsed[key] = int(val)
            except ValueError:
                parsed[key] = val
    return parsed


def validate_ddos_rule(rule: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    missing = sorted(REQUIRED_KEYS - set(rule.keys()))
    if missing:
        errors.append(f"missing required keys: {', '.join(missing)}")
        return False, errors

    extra = sorted(set(rule.keys()) - REQUIRED_KEYS)
    if extra:
        errors.append(f"unexpected keys: {', '.join(extra)}")

    if len(str(rule["rule_id"])) < 4:
        errors.append("rule_id must be at least 4 characters")

    tier = str(rule["defense_tier"])
    if tier not in ALLOWED_TIERS:
        errors.append(f"unsupported defense_tier: {tier}")

    prio = rule["priority"]
    if type(prio) is not int or prio < 1 or prio > 1000:
        errors.append("priority must be an integer between 1 and 1000")

    action = str(rule["mitigation_action"])
    if action not in ALLOWED_ACTIONS:
        errors.append(f"unsupported mitigation_action: {action}")

    rps = rule["rate_limit_rps"]
    if type(rps) is not int or rps < 10 or rps > 1000000:
        errors.append("rate_limit_rps must be an integer between 10 and 1000000")

    burst = rule["burst_multiplier"]
    if type(burst) is not int or burst < 1 or burst > 10:
        errors.append("burst_multiplier must be an integer between 1 and 10")

    for flag_key in ("syn_flood_protection", "waf_managed_rules", "origin_lock_enforced"):
        if type(rule[flag_key]) is not bool:
            errors.append(f"{flag_key} must be a boolean")

    if len(str(rule["owner_team"])) < 2:
        errors.append("owner_team must be at least 2 characters")

    return (len(errors) == 0), errors


def evaluate_rule_controls(rule: dict[str, Any]) -> list[str]:
    controls: list[str] = []
    if rule.get("syn_flood_protection") is True:
        controls.append("syn_flood_protection")
    if rule.get("waf_managed_rules") is True:
        controls.append("waf_managed_rules")
    if rule.get("origin_lock_enforced") is True:
        controls.append("origin_lock_enforced")
    return controls


def load_ddos_rules(rule_dir: Path) -> list[tuple[str, dict[str, Any]]]:
    items: list[tuple[str, dict[str, Any]]] = []
    for p in sorted(rule_dir.glob("*.yaml")):
        items.append((p.stem, parse_ddos_yaml(p.read_text(encoding="utf-8"))))
    return items


def compile_ddos_rules(root: Path) -> dict[str, Any]:
    rule_dir = root / "rule-profiles"
    gen_dir = root / "generated"
    unified_dir = gen_dir / "unified-reports"
    unified_dir.mkdir(parents=True, exist_ok=True)

    items = load_ddos_rules(rule_dir)
    if not items:
        raise ValueError("no DDoS rule YAML files found in rule-profiles/")

    for name, rule in items:
        ok, errs = validate_ddos_rule(rule)
        if not ok:
            raise ValueError(f"DDoS rule {name} invalid: {'; '.join(errs)}")

    ledger = DdosAuditLedger()
    compiled: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []

    for name, rule in items:
        tier = rule["defense_tier"]
        tier_dir = gen_dir / tier
        tier_dir.mkdir(parents=True, exist_ok=True)

        controls = evaluate_rule_controls(rule)
        payload = {
            "rule_id": rule["rule_id"],
            "defense_tier": rule["defense_tier"],
            "priority": rule["priority"],
            "mitigation_action": rule["mitigation_action"],
            "rate_limit_rps": rule["rate_limit_rps"],
            "burst_multiplier": rule["burst_multiplier"],
            "syn_flood_protection": rule["syn_flood_protection"],
            "waf_managed_rules": rule["waf_managed_rules"],
            "origin_lock_enforced": rule["origin_lock_enforced"],
            "owner_team": rule["owner_team"],
            "active_controls": controls,
        }
        rows.append(payload)

        out_path = tier_dir / f"{name}.json"
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        entry = ledger.append("compiled_ddos_rule", payload)
        compiled.append({
            "name": name,
            "rule_json": str(out_path.relative_to(root)),
            "active_controls": controls,
            "hash": entry.entry_hash,
        })

    csv_path = unified_dir / "ddos-policy-matrix.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "rule_id",
            "defense_tier",
            "priority",
            "mitigation_action",
            "rate_limit_rps",
            "burst_multiplier",
            "syn_flood_protection",
            "waf_managed_rules",
            "origin_lock_enforced",
            "owner_team",
            "active_controls",
        ])
        for row in rows:
            writer.writerow([
                row["rule_id"],
                row["defense_tier"],
                row["priority"],
                row["mitigation_action"],
                row["rate_limit_rps"],
                row["burst_multiplier"],
                row["syn_flood_protection"],
                row["waf_managed_rules"],
                row["origin_lock_enforced"],
                row["owner_team"],
                "|".join(row["active_controls"]),
            ])

    chain_ok, _ = ledger.verify()
    return {
        "compiled_count": len(compiled),
        "chain_valid": chain_ok,
        "matrix_csv": str(csv_path.relative_to(root)),
        "rules": compiled,
    }


def run_validate(root: Path) -> int:
    items = load_ddos_rules(root / "rule-profiles")
    if not items:
        print("x no DDoS rule YAML files found in rule-profiles/")
        return 1
    failed = 0
    for name, rule in items:
        ok, errs = validate_ddos_rule(rule)
        if ok:
            controls = evaluate_rule_controls(rule)
            ctrl_str = ",".join(controls) if controls else "none"
            print(
                f"ok {name}: {rule['rule_id']} tier={rule['defense_tier']} prio={rule['priority']} "
                f"action={rule['mitigation_action']} rps={rule['rate_limit_rps']} controls={ctrl_str}"
            )
        else:
            failed += 1
            print(f"x {name}: {'; '.join(errs)}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ddosctl")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    sub.add_parser("compile")
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parents[2]
    if args.cmd == "validate":
        return run_validate(root)
    if args.cmd == "compile":
        try:
            summary = compile_ddos_rules(root)
        except ValueError as exc:
            print(f"x {exc}")
            return 1
        print(json.dumps(summary, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
