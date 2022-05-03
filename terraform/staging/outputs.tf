# --------------- #
### IAM OUTPUTS ###
# --------------- #
output "iam_users" {
  description = "IAM users managed by terraform"
  value       = module.iam.iam_users
}

# # --------------- #
# ### RDS OUTPUTS ###
# # --------------- #
output "db_host" {
  value = module.rds.db_host
}

output "db_port" {
  value = module.rds.db_port
}
