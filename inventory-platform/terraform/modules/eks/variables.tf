variable "cluster_name"    { type = string }
variable "cluster_version" { type = string }
variable "vpc_id"          { type = string }
variable "private_subnets" { type = list(string) }
variable "environment"     { type = string }

output "cluster_endpoint"       { value = aws_eks_cluster.main.endpoint }
output "cluster_name"           { value = aws_eks_cluster.main.name }
output "cluster_ca_certificate" { value = aws_eks_cluster.main.certificate_authority[0].data }
output "node_security_group_id" { value = aws_security_group.nodes.id }
output "oidc_provider_arn"      { value = aws_iam_openid_connect_provider.eks.arn }
