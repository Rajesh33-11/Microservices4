variable "cluster_name" {}; variable "cluster_version" {}
variable "vpc_id" {}; variable "private_subnets" { type = list(string) }; variable "environment" {}

resource "aws_iam_role" "cluster" {
  name = "${var.cluster_name}-cluster-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Action = "sts:AssumeRole", Effect = "Allow", Principal = { Service = "eks.amazonaws.com" } }]
  })
}
resource "aws_iam_role_policy_attachment" "cluster" {
  policy_arn = "arn:aws:iam::aws:policy/AmazonEKSClusterPolicy"
  role       = aws_iam_role.cluster.name
}

resource "aws_eks_cluster" "main" {
  name     = var.cluster_name
  version  = var.cluster_version
  role_arn = aws_iam_role.cluster.arn
  vpc_config {
    subnet_ids              = var.private_subnets
    endpoint_private_access = true
    endpoint_public_access  = false
  }
  enabled_cluster_log_types = ["api","audit","authenticator"]
  depends_on = [aws_iam_role_policy_attachment.cluster]
}

resource "aws_iam_role" "nodes" {
  name = "${var.cluster_name}-node-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Action = "sts:AssumeRole", Effect = "Allow", Principal = { Service = "ec2.amazonaws.com" } }]
  })
}
resource "aws_iam_role_policy_attachment" "node_policies" {
  for_each   = toset(["arn:aws:iam::aws:policy/AmazonEKSWorkerNodePolicy","arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryReadOnly","arn:aws:iam::aws:policy/AmazonEKS_CNI_Policy"])
  policy_arn = each.value
  role       = aws_iam_role.nodes.name
}

resource "aws_eks_node_group" "general" {
  cluster_name    = aws_eks_cluster.main.name
  node_group_name = "${var.cluster_name}-nodes"
  node_role_arn   = aws_iam_role.nodes.arn
  subnet_ids      = var.private_subnets
  instance_types  = ["t3.medium"]
  scaling_config  { min_size = 2; max_size = 10; desired_size = 2 }
  tags            = { Name = "${var.cluster_name}-nodes" }
  depends_on      = [aws_iam_role_policy_attachment.node_policies]
}

resource "aws_security_group" "nodes" {
  name   = "${var.cluster_name}-nodes-sg"
  vpc_id = var.vpc_id
  ingress { from_port = 0; to_port = 65535; protocol = "tcp"; self = true }
  egress  { from_port = 0; to_port = 0;     protocol = "-1"; cidr_blocks = ["0.0.0.0/0"] }
}

data "tls_certificate" "eks"          { url = aws_eks_cluster.main.identity[0].oidc[0].issuer }
resource "aws_iam_openid_connect_provider" "eks" {
  client_id_list  = ["sts.amazonaws.com"]
  thumbprint_list = [data.tls_certificate.eks.certificates[0].sha1_fingerprint]
  url             = aws_eks_cluster.main.identity[0].oidc[0].issuer
}

output "cluster_endpoint"       { value = aws_eks_cluster.main.endpoint }
output "cluster_name"           { value = aws_eks_cluster.main.name }
output "node_security_group_id" { value = aws_security_group.nodes.id }
output "oidc_provider_arn"      { value = aws_iam_openid_connect_provider.eks.arn }
