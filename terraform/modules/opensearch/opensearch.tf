locals {
  domain_name = "${var.env}-${var.name}-cluster"
}

data "aws_caller_identity" "current" {}

# Create service linked role for domain
resource "aws_iam_service_linked_role" "opensearch_role" {
  aws_service_name = "opensearchservice.amazonaws.com"
  description      = "Allows Amazon OpenSearch to manage AWS resources for a domain on your behalf."
}

# Create OpenSearch domain
resource "aws_opensearch_domain" "main_domain" {
  domain_name    = local.domain_name
  engine_version = "OpenSearch_1.2"
  tags           = var.tags
  depends_on     = [aws_iam_service_linked_role.opensearch_role]

  cluster_config {
    dedicated_master_count = 1
    instance_count         = var.opensearch_nodes
    instance_type          = var.opensearch_engine_type
    zone_awareness_enabled = true
  }

  vpc_options {
    subnet_ids         = slice(var.private_subnets, 0, 2)
    security_group_ids = [var.opensearch_sg_id]
  }

  ebs_options {
    ebs_enabled = true
    volume_size = 30
  }

  access_policies = jsonencode({
    "Version" : "2012-10-17",
    "Statement" : [
      {
        "Action" : "es:*",
        "Principal" : "*",
        "Effect" : "Allow",
        "Resource" : "arn:aws:es:${var.aws_region}:${data.aws_caller_identity.current.account_id}:domain/${local.domain_name}/*"
      }
    ]
  })
}

# Output for variables
output "opensearch_endpoint" {
  value = aws_opensearch_domain.main_domain.endpoint
}
