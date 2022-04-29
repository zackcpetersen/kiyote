locals {
  tags = merge(var.tags, { Name : "ECS" })
}

# Create SSM Parameters
resource "aws_ssm_parameter" "django_secret_key" {
  name        = "/${var.name}/${var.env}/SECRET_KEY"
  description = "Django secret key"
  type        = "SecureString"
  value       = var.django_secret_key

  tags = local.tags
}
resource "aws_ssm_parameter" "db_name" {
  name        = "/${var.name}/${var.env}/DB_NAME"
  description = "Postgres database name"
  type        = "SecureString"
  value       = var.db_name

  tags = local.tags
}
resource "aws_ssm_parameter" "db_user" {
  name        = "/${var.name}/${var.env}/DB_USER"
  description = "Postgres database username"
  type        = "SecureString"
  value       = var.db_user

  tags = local.tags
}
resource "aws_ssm_parameter" "db_password" {
  name        = "/${var.name}/${var.env}/DB_PASSWORD"
  description = "Postgres database password"
  type        = "SecureString"
  value       = var.db_password

  tags = local.tags
}
resource "aws_ssm_parameter" "db_host" {
  name        = "/${var.name}/${var.env}/DB_HOST"
  description = "Postgres database name"
  type        = "SecureString"
  value       = var.db_host

  tags = local.tags
}
resource "aws_ssm_parameter" "db_port" {
  name        = "/${var.name}/${var.env}/DB_PORT"
  description = "Postgres database port"
  type        = "String"
  value       = var.db_port

  tags = local.tags
}
resource "aws_ssm_parameter" "aws_access_key_id" {
  name        = "/${var.name}/${var.env}/AWS_ACCESS_KEY_ID"
  description = "Access key for AWS login"
  type        = "SecureString"
  value       = var.ecs_django_static_s3_access_creds["access_key"]

  tags = local.tags
}
resource "aws_ssm_parameter" "aws_secret_access_key" {
  name        = "/${var.name}/${var.env}/AWS_SECRET_ACCESS_KEY"
  description = "Password for AWS login"
  type        = "SecureString"
  value       = var.ecs_django_static_s3_access_creds["secret_access_key"]

  tags = local.tags
}
resource "aws_ssm_parameter" "redis_host" {
  name        = "/${var.name}/${var.env}/REDIS_HOST"
  description = "URL for redis host"
  type        = "SecureString"
  value       = var.redis_host

  tags = local.tags
}
resource "aws_ssm_parameter" "celery_broker_url" {
  name        = "/${var.name}/${var.env}/CELERY_BROKER_URL"
  description = "URL for celery broker"
  type        = "SecureString"
  value       = var.celery_broker_url

  tags = local.tags
}
resource "aws_ssm_parameter" "celery_result_backend" {
  name        = "/${var.name}/${var.env}/CELERY_RESULT_BACKEND"
  description = "URL for celery result backend"
  type        = "SecureString"
  value       = var.celery_result_backend

  tags = local.tags
}
resource "aws_ssm_parameter" "elastic_search_url" {
  name        = "/${var.name}/${var.env}/ELASTIC_SEARCH_URL"
  description = "URL for ElasticSearch"
  type        = "SecureString"
  value       = var.elastic_search_url

  tags = local.tags
}
resource "aws_ssm_parameter" "email_host_password" {
  name        = "/${var.name}/${var.env}/EMAIL_HOST_PASSWORD"
  description = "Password for email host"
  type        = "SecureString"
  value       = var.email_host_password

  tags = local.tags
}
