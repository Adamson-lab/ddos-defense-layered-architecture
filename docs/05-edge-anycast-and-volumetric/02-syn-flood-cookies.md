# SYN Flood Cookies

Documents `syn_flood_protection` and `SYN_COOKIE` mitigation in `defense-tiers/l3-l4-volumetric`.

## Reference

- Rule profiles live in `rule-profiles/*.yaml` and follow `schema/ddos_rule.schema.json`.
- Defaults live in `config/ddos_defaults.json`.
- Run `PYTHONPATH=src python3 -m ddosctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
