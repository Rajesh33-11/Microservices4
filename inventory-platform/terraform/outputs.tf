output "eks_cluster_endpoint"  { value = module.eks.cluster_endpoint }
output "eks_cluster_name"      { value = module.eks.cluster_name }
output "rds_endpoint"          { value = module.rds.db_endpoint; sensitive = true }
output "ecr_repository_urls"   { value = module.ecr.repository_urls }
output "s3_bucket_name"        { value = module.s3.bucket_name }
output "vpc_id"                { value = module.vpc.vpc_id }
output "pod_role_arn"          { value = aws_iam_role.pod_role.arn }
