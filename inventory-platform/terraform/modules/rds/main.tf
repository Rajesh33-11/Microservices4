variable "db_name" {}; variable "db_username" { sensitive = true }; variable "db_password" { sensitive = true }
variable "vpc_id" {}; variable "private_subnets" { type = list(string) }
variable "eks_security_group_id" {}; variable "environment" {}

resource "aws_db_subnet_group" "main" {
  name       = "${var.environment}-db-subnet"
  subnet_ids = var.private_subnets
}

resource "aws_security_group" "rds" {
  name   = "${var.environment}-rds-sg"
  vpc_id = var.vpc_id
  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [var.eks_security_group_id]
  }
}

resource "aws_db_instance" "main" {
  identifier            = "${var.environment}-inventory-db"
  engine                = "postgres"
  engine_version        = "15.4"
  instance_class        = "db.t3.medium"
  allocated_storage     = 20
  max_allocated_storage = 100
  storage_type          = "gp3"
  storage_encrypted     = true
  db_name               = var.db_name
  username              = var.db_username
  password              = var.db_password
  db_subnet_group_name  = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.rds.id]
  publicly_accessible   = false
  multi_az              = true
  backup_retention_period = 7
  performance_insights_enabled = true
  skip_final_snapshot   = false
  final_snapshot_identifier = "${var.environment}-final-snapshot"
  tags = { Name = "${var.environment}-inventory-db" }
}

output "db_endpoint" { value = aws_db_instance.main.address; sensitive = true }
output "db_port"     { value = aws_db_instance.main.port }
