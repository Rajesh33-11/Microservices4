variable "bucket_name" {}; variable "environment" {}

resource "aws_s3_bucket" "docs" {
  bucket        = var.bucket_name
  force_destroy = false
}
resource "aws_s3_bucket_versioning" "docs"    { bucket = aws_s3_bucket.docs.id; versioning_configuration { status = "Enabled" } }
resource "aws_s3_bucket_server_side_encryption_configuration" "docs" {
  bucket = aws_s3_bucket.docs.id
  rule   { apply_server_side_encryption_by_default { sse_algorithm = "AES256" } }
}
resource "aws_s3_bucket_public_access_block" "docs" {
  bucket                  = aws_s3_bucket.docs.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

output "bucket_name" { value = aws_s3_bucket.docs.bucket }
output "bucket_arn"  { value = aws_s3_bucket.docs.arn }
