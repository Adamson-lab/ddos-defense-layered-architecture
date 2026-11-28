from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ddosctl.cli import (
    compile_ddos_rules,
    evaluate_rule_controls,
    parse_ddos_yaml,
    run_validate,
    validate_ddos_rule,
)
from ledger.ddos_chain import DdosAuditLedger
from scripts.doctor import run_doctor


class TestLayeredDdosDefense(unittest.TestCase):
    def test_validate_and_reject_invalid_rules(self) -> None:
        valid = {
            "rule_id": "ddos-test-001",
            "defense_tier": "l7-waf",
            "priority": 300,
            "mitigation_action": "RATE_LIMIT",
            "rate_limit_rps": 15000,
            "burst_multiplier": 2,
            "syn_flood_protection": False,
            "waf_managed_rules": True,
            "origin_lock_enforced": True,
            "owner_team": "edge-sec",
        }
        ok, errs = validate_ddos_rule(valid)
        self.assertTrue(ok, errs)
        self.assertEqual(evaluate_rule_controls(valid), ["waf_managed_rules", "origin_lock_enforced"])

        bad = {
            "rule_id": "x",
            "defense_tier": "unknown-tier",
            "priority": 5000,
            "mitigation_action": "DROP_ALL",
            "rate_limit_rps": 1,
            "burst_multiplier": 99,
            "syn_flood_protection": "yes",
            "waf_managed_rules": 1,
            "origin_lock_enforced": "no",
            "owner_team": "a",
        }
        bad_ok, bad_errs = validate_ddos_rule(bad)
        self.assertFalse(bad_ok)
        self.assertGreaterEqual(len(bad_errs), 7)

    def test_compile_and_ddos_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "rule-profiles").mkdir()
            (root / "rule-profiles" / "sample-rule.yaml").write_text(
                "rule_id: ddos-sample-001\n"
                "defense_tier: edge-anycast\n"
                "priority: 100\n"
                "mitigation_action: SCRUB\n"
                "rate_limit_rps: 500000\n"
                "burst_multiplier: 3\n"
                "syn_flood_protection: true\n"
                "waf_managed_rules: false\n"
                "origin_lock_enforced: false\n"
                "owner_team: edge-ops\n",
                encoding="utf-8",
            )
            summary = compile_ddos_rules(root)
            self.assertEqual(summary["compiled_count"], 1)
            self.assertTrue(summary["chain_valid"])
            self.assertTrue((root / summary["rules"][0]["rule_json"]).exists())
            self.assertTrue((root / summary["matrix_csv"]).exists())

    def test_doctor_and_validate_on_repo(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(run_doctor(root), 0)
        self.assertEqual(run_validate(root), 0)

    def test_yaml_parser_and_ledger_tamper_detection(self) -> None:
        parsed = parse_ddos_yaml("syn_flood_protection: true\npriority: 100\ndefense_tier: edge-anycast\n")
        self.assertEqual(parsed, {"syn_flood_protection": True, "priority": 100, "defense_tier": "edge-anycast"})

        ledger = DdosAuditLedger()
        ledger.append("add_rule", {"rule_id": "r1"})
        ledger.append("compile_rule", {"rule_id": "r2"})
        self.assertTrue(ledger.verify()[0])

        # Mutate first entry hash to verify chain tamper detection.
        ledger._entries[0] = ledger._entries[0].__class__(
            seq=1,
            prev_hash="0" * 64,
            operation="add_rule",
            payload_json='{"rule_id":"r1"}',
            entry_hash="f" * 64,
        )
        ok, _ = ledger.verify()
        self.assertFalse(ok)

    def test_bench_ddos_validation(self) -> None:
        sample = {
            "rule_id": "ddos-bench-001",
            "defense_tier": "l3-l4-volumetric",
            "priority": 200,
            "mitigation_action": "SYN_COOKIE",
            "rate_limit_rps": 250000,
            "burst_multiplier": 2,
            "syn_flood_protection": True,
            "waf_managed_rules": False,
            "origin_lock_enforced": False,
            "owner_team": "network-edge",
        }
        iters = 2000
        t0 = time.perf_counter()
        for _ in range(iters):
            ok, _ = validate_ddos_rule(sample)
            self.assertTrue(ok)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        print(f"BENCH validate_ddos_rule ({iters} ops): {elapsed_ms:.2f} ms ({(elapsed_ms / iters) * 1000:.2f} us/op)")


if __name__ == "__main__":
    unittest.main()
