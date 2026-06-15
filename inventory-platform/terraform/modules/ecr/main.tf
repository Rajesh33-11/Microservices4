variable "service_names" { type = list(string) }; variable "environment" {}

resource "aws_ecr_repository" "services" {
  for_each             = toset(var.service_names)
  name                 = each.key
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration { scan_on_push = true }
}

resource "aws_ecr_lifecycle_policy" "cleanup" {
  for_each   = aws_ecr_repository.services
  repository = each.value.name
  policy = jsonencode({ rules = [
    { rulePriority = 1, description = "Keep 10 tagged", selection = { tagStatus = "tagged", tagPrefixList = ["v"], countType = "imageCountMoreThan", countNumber = 10 }, action = { type = "expire" } },
    { rulePriority = 2, description = "Delete untagged after 1 day", selection = { tagStatus = "untagged", countType = "sinceImagePushed", countUnit = "days", countNumber = 1 }, action = { type = "expire" } }
  ]})
}

output "repository_urls" { value = { for k, v in aws_ecr_repository.services : k => v.repository_url } }
