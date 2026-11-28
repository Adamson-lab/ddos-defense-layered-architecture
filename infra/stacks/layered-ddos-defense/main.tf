terraform {
  required_version = ">= 1.6.0"
}

module "edge_anycast" {
  source      = "../../modules/anycast-edge-tier"
  edge_region = "global-anycast"
}

module "volumetric_l3l4" {
  source = "../../modules/volumetric-mitigation-tier"
}

module "l7_waf" {
  source = "../../modules/l7-waf-ratelimit-tier"
}

module "origin_shield" {
  source = "../../modules/origin-shield-tier"
}

output "layered_ddos_stack_summary" {
  value = "${module.edge_anycast.anycast_edge_binding} | ${module.volumetric_l3l4.volumetric_tier_binding} | ${module.l7_waf.l7_waf_tier_binding} | ${module.origin_shield.origin_shield_binding}"
}
