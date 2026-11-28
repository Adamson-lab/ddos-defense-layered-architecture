# ADR 0005: SHA-256 DDoS Audit Ledger

Chains every compiled rule in `ledger/ddos_chain.py` using SHA-256 digests.

## Reference

- Rule profiles live in `rule-profiles/*.yaml` and follow `schema/ddos_rule.schema.json`.
- Defaults live in `config/ddos_defaults.json`.
- Run `PYTHONPATH=src python3 -m ddosctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
