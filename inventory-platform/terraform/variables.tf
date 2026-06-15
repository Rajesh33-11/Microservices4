variable "aws_region"         { default = "ap-south-1" }
variable "environment"        { default = "prod" }
variable "vpc_cidr"           { default = "10.0.0.0/16" }
variable "availability_zones" { default = ["ap-south-1a","ap-south-1b"] }
variable "cluster_name"       { default = "inventory-prod" }
variable "cluster_version"    { default = "1.29" }
variable "db_username"        { default = "inventoryadmin"; sensitive = true }
variable "db_password"        { sensitive = true }
