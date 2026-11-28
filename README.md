# DDoS Defense Layered Architecture

Layered DDoS defense rule validation across four defense tiers (`edge-anycast`, `l3-l4-volumetric`, `l7-waf`, `origin-shield`), mitigation action and control flag evaluation (`syn_flood_protection`, `waf_managed_rules`, `origin_lock_enforced`), Rego policy rules, Terraform module skeletons, SHA-256 audit chaining, and deterministic JSON and CSV compilation.

Built and tested on Python 3.11+ (3.12 in container).

## 1. Executive summary

Defending applications against volumetric, SYN/UDP, and L7 DDoS floods is harder when edge scrubbing, rate limits, WAF rules, and origin protections are configured inconsistently. This repository defines layered defense rules in `rule-profiles/*.yaml`, validates tier names, mitigation actions, priority (`1..1000`), rate limits (`10..1000000` rps), burst multipliers (`1..10`), and boolean control flags via `ddosctl`, and compiles per-tier JSON files plus `generated/unified-reports/ddos-policy-matrix.csv`.

It separates DDoS rule validation, control evaluation, and artifact compilation from live edge or cloud APIs so engineers can test and review policy changes locally without cloud credentials.

## 2. Business context

| Item | Statement |
| --- | --- |
| Problem | Uncoordinated DDoS controls across edge, transport, application, and origin layers with inconsistent rate and burst bounds |
| Stakeholders | Network security and DDoS engineers, infrastructure architects, SRE and incident response teams |
| Drivers | Consistent layered DDoS rule validation, explicit control flags, reproducible JSON and CSV policy exports |
| Constraints | Local validation and unit tests run without live edge networks or cloud credentials; `terraform`/`tofu` and `opa` are optional |
| Validation scope | Rule profile validation, control evaluation, negative tests, JSON/CSV compilation, doctor checks, and unit tests run directly in this repo |

## 3. Architecture at a glance

### Layered DDoS Defense Topology

```mermaid
flowchart TB
    subgraph EdgeTier["Tier 1: Anycast Edge Scrubbing"]
        Anycast["Anycast BGP Edge PoPs"]
        Scrub["Scrubbing Dispatch (SCRUB)"]
        Anycast --> Scrub
    end

    subgraph VolumetricTier["Tier 2: L3/L4 Volumetric Mitigation"]
        Syn["SYN Cookies & Packet Filter"]
        Scrub --> Syn
    end

    subgraph AppTier["Tier 3: L7 WAF & Rate Limiting"]
        Waf["WAF Rules & Token Bucket Rate Limiter"]
        Syn --> Waf
    end

    subgraph OriginTier["Tier 4: Origin Shield"]
        Shield["Origin Shield & Verified Allowlist"]
        Origin["Protected Origin Pool"]
        Waf --> Shield
        Shield --> Origin
    end
```

### Rule Validation and Compilation Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Eng as Engineer or CI
    participant CLI as ddosctl.cli
    participant Ledger as DdosAuditLedger
    participant Gen as generated/

    Eng->>CLI: validate rule-profiles/*.yaml
    alt Invalid tier, action, priority, rate_limit_rps, burst, or booleans
        CLI-->>Eng: exit 1 with validation errors
    else Valid layered DDoS defense rules
        CLI->>Gen: write sorted tier JSON & ddos-policy-matrix.csv
        CLI->>Ledger: append(compiled_ddos_rule)
        Ledger-->>CLI: verified entry_hash
        CLI-->>Eng: exit 0 with compilation summary
    end
```

### DDoS Rule Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Drafted
    Drafted --> Validated: validate_ddos_rule() ok
    Drafted --> Rejected: schema or bounds check fails
    Validated --> Compiled: compile_ddos_rules() writes JSON & CSV
    Compiled --> Audited: DdosAuditLedger.verify() ok
    Rejected --> [*]
    Audited --> [*]
```

### DDoS Artifact Compilation Pipeline

```mermaid
flowchart LR
    Yaml["rule-profiles/*.yaml"] --> Parser["parse_ddos_yaml"]
    Parser --> Validator["validate_ddos_rule"]
    Validator --> Controls["evaluate_rule_controls"]
    Controls --> Compiler["compile_ddos_rules"]
    Compiler --> TierJson["generated/<tier>/*.json"]
    Compiler --> Csv["generated/unified-reports/ddos-policy-matrix.csv"]
    Compiler --> Ledger["DdosAuditLedger"]
```

### Governance and IaC Boundaries

```mermaid
flowchart TB
    subgraph GovernancePlane["Config, Schema, and Policy"]
        Cfg["config/ddos_defaults.json"]
        Schema["schema/ddos_rule.schema.json"]
        Doc["scripts/doctor.py"]
        Rego["policies/ddos_defense.rego"]
    end

    subgraph TerraformPlane["Terraform Modules and Stack"]
        M1["infra/modules/anycast-edge-tier"]
        M2["infra/modules/volumetric-mitigation-tier"]
        M3["infra/modules/l7-waf-ratelimit-tier"]
        M4["infra/modules/origin-shield-tier"]
        Stack["infra/stacks/layered-ddos-defense"]
        M1 --> Stack
        M2 --> Stack
        M3 --> Stack
        M4 --> Stack
    end

    Doc --> Cfg
    Doc --> Schema
    Rego -.->|"Policy rule reference"| M3
```

All 40 Mermaid diagram sources (5 core diagrams plus 35 additional diagrams) are stored under `diagrams/` (`diagrams/core/`, `diagrams/edge-and-volumetric/`, `diagrams/application-and-rate-limit/`, and `diagrams/origin-and-ledger/`).

## 4. Key design decisions

| Decision | Choice | Rejected alternative |
| --- | --- | --- |
| Rule source format | YAML rule profiles under `rule-profiles/*.yaml` | Ad-hoc edge console edits without Git review |
| Layered defense tiers | Four tiers (`edge-anycast`, `l3-l4-volumetric`, `l7-waf`, `origin-shield`) | Single-layer filtering without origin lock or edge scrubbing |
| Dual output format | Write per-rule `.json` files by tier plus `generated/unified-reports/ddos-policy-matrix.csv` | JSON-only or CSV-only output |
| Integrity tracking | Append SHA-256 chained entries via `DdosAuditLedger` | Unchained rule compilation without tamper verification |

## 5. Scope

- In scope: YAML DDoS rule parsing, schema/tier/action/priority/rate-limit/burst/boolean validation, active control derivation, negative tests, tier JSON and `ddos-policy-matrix.csv` compilation, SHA-256 audit ledger verification, tier metadata under `defense-tiers/`, telemetry sample under `telemetry-samples/`, policy template under `policy-templates/`, Rego policy file, Terraform module/stack skeletons, 40 Mermaid diagram files under `diagrams/`, and 48 Markdown files under `docs/`.
- Out of scope: live BGP route injection, live edge scrubbing activation, live WAF/CDN provisioning, or automated production Terraform apply.
- Assumptions: `rule-profiles/*.yaml` files use flat `key: value` lines and conform to `schema/ddos_rule.schema.json`.

## 6. Technology stack and why

| Component | Choice | Why |
| --- | --- | --- |
| Validator and compiler | Python 3.11+ (`ddosctl`) | Uses Python standard library (`csv`, `json`, `hashlib`, `unittest`) with zero required third-party packages |
| Policy rules | Open Policy Agent Rego (`policies/ddos_defense.rego`) | Expresses DDoS rule validation rules alongside code |
| IaC and templates | Terraform HCL (`infra/*`) and JSON template (`policy-templates/*`) | Organizes edge, volumetric, L7 WAF, and origin shield modules cleanly |
| Diagrams and docs | 40 Mermaid `.mmd` files and 48 Markdown files under `docs/` | Documents layered DDoS architecture, ADRs, operations, security, volumetric/L7/origin tiers, and testing in depth |

## 7. Quick start (no live edge networks or cloud credentials needed)

```bash
git clone https://github.com/Adamson-lab/ddos-defense-layered-architecture && cd ddos-defense-layered-architecture
PYTHONPATH=src python3 -m ddosctl.cli validate
PYTHONPATH=src python3 -m ddosctl.cli compile
python3 scripts/doctor.py
python3 -m unittest discover -s tests -p "test_*.py" -v
```

Optional tooling: `terraform`/`tofu` and `opa` are not required to run the commands above.

## 8. Repository map

| Path | Content |
| --- | --- |
| `rule-profiles/` | Layered DDoS rule profile manifests (`*.yaml`) |
| `defense-tiers/`, `telemetry-samples/` | Tier metadata (`edge-anycast-scrubbing`, `l3-l4-volumetric`, `l7-waf-bot-ratelimit`, `origin-shield-hardening`) and sample telemetry |
| `schema/`, `config/` | DDoS rule JSON Schema and defaults (`ddos_defaults.json`) |
| `src/ddosctl/` | YAML parser, rule validator, control evaluator, and JSON/CSV compiler |
| `ledger/` | SHA-256 hash-chained audit log (`DdosAuditLedger`) |
| `generated/` | Compiled `.json` rules by tier and `unified-reports/ddos-policy-matrix.csv` |
| `policy-templates/` | DDoS rule summary JSON template (`ddos-rule-summary.json.tmpl`) |
| `infra/modules/`, `infra/stacks/` | Terraform modules for all 4 tiers and `layered-ddos-defense` stack |
| `policies/` | Rego policy rules (`policies/ddos_defense.rego`) |
| `scripts/` | Doctor check (`scripts/doctor.py`) and evidence collector (`scripts/collect_evidence.py`) |
| `diagrams/`, `docs/` | 40 Mermaid `.mmd` diagrams across 4 subdirs and 48 docs across 8 subdirs |
| `tests/`, `benchmarks/` | Unit, negative validation, ledger tamper, determinism, and benchmark tests |

## 9. Non-functional targets

| Quality | Target | Evidence |
| --- | --- | --- |
| Schema and bounds safety | Reject invalid tiers, actions, out-of-range priority/RPS/burst values, or non-boolean flags | `test_validate_and_reject_invalid_rules` |
| Control evaluation | Derive active boolean controls consistently across rule profiles | `test_validate_and_reject_invalid_rules` and `test_compile_and_ddos_ledger` |
| Tamper detection | Mutating a chained entry fails `verify()` | `test_yaml_parser_and_ledger_tamper_detection` |
| Zero live edge dependency at test time | Full test suite runs locally without live edge networks or cloud credentials | `python3 -m unittest discover -s tests -p "test_*.py" -v` |

## 10. Cost, security, operations, testing

- Architecture docs: `docs/01-architecture/`
- Architecture decision records: `docs/02-adr/`
- Operations runbooks: `docs/03-operations/`
- Security and threat model docs: `docs/04-security/`
- Edge anycast and volumetric docs: `docs/05-edge-anycast-and-volumetric/`
- L7 WAF and rate limiting docs: `docs/06-l7-waf-and-rate-limiting/`
- Origin shield and failover docs: `docs/07-origin-shield-and-failover/`
- Observability and testing docs: `docs/08-observability-and-testing/`

## 11. Validation status (read this)

| Check | Status | Notes |
| --- | --- | --- |
| DDoS rule validation, control evaluation, and negative cases | Tested | Verified via `PYTHONPATH=src python3 -m ddosctl.cli validate` and `tests/test_ddosctl.py` |
| Tier JSON and `ddos-policy-matrix.csv` compilation | Tested | Verified via `PYTHONPATH=src python3 -m ddosctl.cli compile` |
| Hash ledger tamper detection | Tested | Verified via `tests/test_ddosctl.py` |
| Live `terraform validate` / `tofu validate` with providers | Not run here | Requires `terraform` or `tofu` binary and provider plugins |
| Live `opa eval` | Not run here | Requires `opa` binary in PATH |
| Live edge/WAF/origin deployment | Not done | Out of scope for local validation harness |

## 12. Trade-offs and known limitations

- `parse_ddos_yaml` parses flat `key: value` lines and does not parse nested YAML lists or multi-line blocks.
- `DdosAuditLedger` validates entries in memory during compilation and does not persist chain state to an external store.
- `infra/modules/*` and `policy-templates/*` provide module and template skeletons without calling live edge or cloud APIs.
- `policies/ddos_defense.rego` defines Rego rules alongside the Python validator rather than invoking an external OPA binary in unit tests.

## 13. Roadmap

- Add optional `terraform` / `tofu` and `opa` checks when those binaries are installed.
- Add duplicate `rule_id` detection across `rule-profiles/*.yaml`.

## 14. Contributing and contact

- See `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and `SECURITY.md`.
- Contact: `favouradamson803@gmail.com`.

## 15. License

MIT.
