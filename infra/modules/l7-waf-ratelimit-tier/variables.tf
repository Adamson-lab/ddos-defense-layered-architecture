variable "default_rate_limit_rps" {
  type        = number
  description = "Baseline HTTP/TLS rate limit threshold in requests per second"
  default     = 25000
}
