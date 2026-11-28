# ADR 0003: Strict Rate, Burst, and Priority Bounds

Enforces `priority` (`1..1000`), `rate_limit_rps` (`10..1000000`), and `burst_multiplier` (`1..10`).

## Reference

- Rule profiles live in `rule-profiles/*.yaml` and follow `schema/ddos_rule.schema.json`.
- Defaults live in `config/ddos_defaults.json`.
- Run `PYTHONPATH=src python3 -m ddosctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
