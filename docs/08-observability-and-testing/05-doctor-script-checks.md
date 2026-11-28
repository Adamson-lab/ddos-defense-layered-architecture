# Doctor Script Checks

Documents `scripts/doctor.py` verification of `config/ddos_defaults.json`, `schema/ddos_rule.schema.json`, and `rule-profiles/*.yaml`.

## Reference

- Rule profiles live in `rule-profiles/*.yaml` and follow `schema/ddos_rule.schema.json`.
- Defaults live in `config/ddos_defaults.json`.
- Run `PYTHONPATH=src python3 -m ddosctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
