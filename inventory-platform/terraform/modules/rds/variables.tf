variable "db_name"               { type = string }
variable "db_username"           { type = string; sensitive = true }
variable "db_password"           { type = string; sensitive = true }
variable "vpc_id"                { type = string }
variable "private_subnets"       { type = list(string) }
variable "eks_security_group_id" { type = string }
variable "environment"           { type = string }

output "db_endpoint" { value = aws_db_instance.main.address; sensitive = true }
output "db_port"     { value = aws_db_instance.main.port }
