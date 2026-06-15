variable "service_names" { type = list(string) }
variable "environment"   { type = string }

output "repository_urls" {
  value = { for k, v in aws_ecr_repository.services : k => v.repository_url }
}
