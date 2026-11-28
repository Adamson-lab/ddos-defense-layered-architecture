# Unit Test Suite

Covers `validate_ddos_rule`, `evaluate_rule_controls`, `compile_ddos_rules`, `DdosAuditLedger`, and `run_doctor` in `tests/test_ddosctl.py`.

## Reference

- Rule profiles live in `rule-profiles/*.yaml` and follow `schema/ddos_rule.schema.json`.
- Defaults live in `config/ddos_defaults.json`.
- Run `PYTHONPATH=src python3 -m ddosctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
