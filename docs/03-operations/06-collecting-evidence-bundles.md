# Collecting Evidence Bundles

Running `python3 scripts/collect_evidence.py` to write `evidence/latest-ddos-run.json`.

## Reference

- Rule profiles live in `rule-profiles/*.yaml` and follow `schema/ddos_rule.schema.json`.
- Defaults live in `config/ddos_defaults.json`.
- Run `PYTHONPATH=src python3 -m ddosctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
