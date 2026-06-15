terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
  backend "s3" {
    bucket = "inventory-terraform-state-YOUR_ACCOUNT"
    key    = "prod/terraform.tfstate"
    region = "ap-south-1"
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project     = "inventory-management"
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}

module "vpc" {
  source             = "./modules/vpc"
  vpc_cidr           = var.vpc_cidr
  environment        = var.environment
  availability_zones = var.availability_zones
}

module "eks" {
  source          = "./modules/eks"
  cluster_name    = var.cluster_name
  cluster_version = var.cluster_version
  vpc_id          = module.vpc.vpc_id
  private_subnets = module.vpc.private_subnet_ids
  environment     = var.environment
}

module "rds" {
  source                = "./modules/rds"
  db_name               = "inventory"
  db_username           = var.db_username
  db_password           = var.db_password
  vpc_id                = module.vpc.vpc_id
  private_subnets       = module.vpc.private_subnet_ids
  eks_security_group_id = module.eks.node_security_group_id
  environment           = var.environment
}

module "ecr" {
  source        = "./modules/ecr"
  service_names = ["inventory-service","order-service","user-service","notification-service"]
  environment   = var.environment
}

module "s3" {
  source      = "./modules/s3"
  bucket_name = "${var.environment}-inventory-documents-${data.aws_caller_identity.current.account_id}"
  environment = var.environment
}

data "aws_caller_identity" "current" {}

# Secrets Manager — DB credentials store
resource "aws_secretsmanager_secret" "db" {
  name        = "${var.environment}/inventory/db-credentials"
  description = "RDS PostgreSQL credentials for inventory platform"
}

resource "aws_secretsmanager_secret_version" "db" {
  secret_id = aws_secretsmanager_secret.db.id
  secret_string = jsonencode({
    host     = module.rds.db_endpoint
    port     = 5432
    dbname   = "inventory"
    username = var.db_username
    password = var.db_password
  })
}

# IAM Role for pods (IRSA) — Secrets Manager access
resource "aws_iam_role" "pod_role" {
  name = "${var.environment}-inventory-pod-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Federated = module.eks.oidc_provider_arn }
      Action    = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringEquals = {
          "${replace(module.eks.oidc_provider_arn, "/^.*oidc-provider\\//", "")}:sub" = "system:serviceaccount:inventory-prod:inventory-sa"
        }
      }
    }]
  })
}

resource "aws_iam_role_policy" "pod_policy" {
  name = "inventory-pod-policy"
  role = aws_iam_role.pod_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["secretsmanager:GetSecretValue"]
        Resource = [aws_secretsmanager_secret.db.arn]
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject","s3:PutObject","s3:DeleteObject"]
        Resource = ["${module.s3.bucket_arn}/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["ses:SendEmail","ses:SendRawEmail"]
        Resource = ["*"]
      }
    ]
  })
}
