# Control Flag Evaluation

Explains `evaluate_rule_controls` across `syn_flood_protection`, `waf_managed_rules`, and `origin_lock_enforced`.

## Reference

- Rule profiles live in `rule-profiles/*.yaml` and follow `schema/ddos_rule.schema.json`.
- Defaults live in `config/ddos_defaults.json`.
- Run `PYTHONPATH=src python3 -m ddosctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
