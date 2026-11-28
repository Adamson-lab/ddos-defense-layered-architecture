# Defense-in-Depth Tier Model

Covers how edge scrubbing, volumetric SYN protection, L7 rate/WAF controls, and origin shield controls work together.

## Reference

- Rule profiles live in `rule-profiles/*.yaml` and follow `schema/ddos_rule.schema.json`.
- Defaults live in `config/ddos_defaults.json`.
- Run `PYTHONPATH=src python3 -m ddosctl.cli validate` and `python3 -m unittest discover -s tests -p "test_*.py" -v` after changes.
