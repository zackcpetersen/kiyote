# --------------- #
### IAM OUTPUTS ###
# --------------- #
output "iam_users" {
  value       = module.iam.iam_users[*]
  description = "IAM users managed by terraform"
}

# --------------- #
### ECR OUTPUTS ###
# --------------- #
output "base_ecr_url" {
  value = split("/", module.ecs.web_ecr_endpoint)[0]
  description = "Base URL for all ECR repos in this AWS account"
}
output "web_ecr_endpoint" {
  value = module.ecs.web_ecr_endpoint
  description = "Endpoint to access Web Container on ECR"
}
output "nginx_ecr_endpoint" {
  value = module.ecs.nginx_ecr_endpoint
  description = "Endpoint to access Nginx Container on ECR"
}
output "worker_ecr_endpoint" {
  value = module.ecs.worker_ecr_endpoint
  description = "Endpoint to access Worker Container on ECR"
}
output "flower_ecr_endpoint" {
  value = module.ecs.flower_ecr_endpoint
  description = "Endpoint to access Flower Container on ECR"
}

output "opensearch_endpoint" {
  value = module.opensearch.opensearch_endpoint
}
