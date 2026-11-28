output "l7_waf_tier_binding" {
  value = "rate-limit-rps=${var.default_rate_limit_rps}"
}
