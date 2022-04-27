# All variable descriptions live in base staging/production vars.tf file

variable "cluster_id" {
  type = string
}

variable "env" {
  type = string
}

variable "tags" {
  type = map(string)
}

variable "aws_region" {
  type = string
}

variable "name" {
  type = string
}

variable "github_repo" {
  type = string
}

variable "ecs_task_execution_role" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "public_subnets" {
  type = list(string)
}

variable "ecr_web_url" {
  type = string
}

variable "ecr_nginx_url" {
  type = string
}

variable "ecr_worker_url" {
  type = string
}

variable "ecr_flower_url" {
  type = string
}

variable "django_secret_key" {
  type    = string
  default = true
}

variable "db_name" {
  type = string
}

variable "db_user" {
  type = string
}

variable "db_password" {
  type = string
}

variable "db_host" {
  type = string
}

variable "db_port" {
  type = number
}

variable "aws_access_key_id" {
  type    = string
  default = "TODO UPDATE ME"
}

variable "aws_secret_access_key" {
  type    = string
  default = "TODO UPDATE ME"
}

variable "redis_host" {
  type    = string
  default = "TODO UPDATE ME"
}

variable "celery_broker_url" {
  type    = string
  default = "TODO UPDATE ME"
}

variable "celery_result_backend" {
  type    = string
  default = "TODO UPDATE ME"
}

variable "elastic_search_url" {
  type    = string
  default = "TODO UPDATE ME"
}

variable "email_host_password" {
  type    = string
  default = "TODO UPDATE ME"
}
