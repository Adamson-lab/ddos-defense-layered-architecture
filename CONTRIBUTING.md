# Contributing

1. Add or update DDoS rule profile manifests under `rule-profiles/*.yaml`.
2. Ensure all required keys and priority/rate-limit/burst/boolean rules match `schema/ddos_rule.schema.json`.
3. Run `PYTHONPATH=src python3 -m ddosctl.cli validate`, `PYTHONPATH=src python3 -m ddosctl.cli compile`, and `python3 -m unittest discover -s tests -p "test_*.py" -v` before opening a pull request.
