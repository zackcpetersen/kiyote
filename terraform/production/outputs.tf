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
output "web_ecr_endpoint" {
  value       = module.ecs.web_ecr_endpoint
  description = "Endpoint to access Web Container on ECR"
}
output "nginx_ecr_endpoint" {
  value       = module.ecs.nginx_ecr_endpoint
  description = "Endpoint to access Nginx Container on ECR"
}
output "worker_ecr_endpoint" {
  value       = module.ecs.worker_ecr_endpoint
  description = "Endpoint to access Worker Container on ECR"
}
output "flower_ecr_endpoint" {
  value       = module.ecs.flower_ecr_endpoint
  description = "Endpoint to access Flower Container on ECR"
}
output "api_testing_lb_url" {
  value       = module.ecs.api_testing_lb_url
  description = "Load balancer url to add as domain in docker images for testing"
}
output "db_host" {
  value = module.rds.db_host
}
