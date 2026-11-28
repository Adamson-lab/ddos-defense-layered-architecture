# ADR 0002: Four Standard Defense Tiers

Standardizes `edge-anycast`, `l3-l4-volumetric`, `l7-waf`, and `origin-shield`.

## Reference

- Rule profiles live in `rule-profiles/*.yaml` and follow `schema/ddos_rule.schema.json`.
- Defaults live in `config/ddos_defaults.json`.
- Run `PYTHONPATH=src python3 -m ddosctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
