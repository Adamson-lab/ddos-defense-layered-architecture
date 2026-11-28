package ddos.defense

import rego.v1

default allow_rule := false

allow_rule if {
	input.defense_tier in {"edge-anycast", "l3-l4-volumetric", "l7-waf", "origin-shield"}
	input.mitigation_action in {"SCRUB", "SYN_COOKIE", "RATE_LIMIT", "BLOCK_CHALLENGE", "ALLOW_VERIFIED"}
	input.priority >= 1
	input.priority <= 1000
	input.rate_limit_rps >= 10
	input.rate_limit_rps <= 1000000
	input.burst_multiplier >= 1
	input.burst_multiplier <= 10
	is_boolean(input.syn_flood_protection)
	is_boolean(input.waf_managed_rules)
	is_boolean(input.origin_lock_enforced)
}
