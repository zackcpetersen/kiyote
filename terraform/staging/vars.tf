variable "env" {
  type        = string
  description = "Environment currently working in"
  default     = "staging"
}

variable "aws_region" {
  type        = string
  description = "Default AWS_REGION"
  default     = "us-west-2"
}

variable "users" {
  type        = list(string)
  description = "Names of IAM users to create"
  default     = ["zack", "kevin"]
}

variable "product_name" {
  type        = string
  description = "Name of product that resources are being created for"
  default     = "kiyote"
}

variable "debug" {
  type        = string
  description = "Turn on/off debug for apps"
}

variable "github_repo" {
  type        = string
  description = "Name of GitHub repository, used for ECS container definition ENV variables"
  default     = "kiyote"
}

variable "db_instance_class" {
  type        = string
  description = "Determines size of database to be created - https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.DBInstanceClass.html"
  default     = "db.t2.micro" # "db.t3.medium" 
}

variable "db_allocated_storage" {
  type        = number
  description = "Number in GB for database initial size"
  default     = 10
}

variable "db_max_storage" {
  type        = number
  description = "Max size for database in GB"
  default     = 100
}

variable "db_port" {
  type        = number
  description = "Port for database"
  default     = 5432
}

variable "elasticache_node_type" {
  type        = string
  description = "Size of nodes to spin up - https://docs.aws.amazon.com/AmazonElastiCache/latest/red-ug/CacheNodes.SupportedTypes.html"
  default     = "cache.t3.micro"
}

variable "elasticache_replication_nodes" {
  type        = number
  description = "Number of replication nodes to create"
  default     = 2
}

variable "elasticache_port" {
  type        = number
  description = "Port for ElastiCache"
  default     = 6379
}

#variable "opensearch_engine_type" {
#  type        = string
#  description = "Size of opensearch engine to run - https://aws.amazon.com/opensearch-service/pricing/"
#  default     = "t3.small.search" # t3.medium.elasticsearch
#}

#variable "opensearch_nodes" {
#  type        = number
#  description = "How many nodes to create"
#  default     = 2
#}

variable "global_tags" {
  type        = map(string)
  description = "Map of tags to apply to all resources"
  default = {
    Environment = "staging"
    Terraform   = true
  }
}

variable "email_host" {
  type        = string
  description = "Host for sending emails"
  default     = "smtp.gmail.com"
}

variable "email_port" {
  type        = number
  description = "Port for sending emails"
  default     = 587
}

variable "email_host_user" {
  type        = string
  description = "Email username to authenticate as"
  default     = "dev@indigoinnovationsinc.com"
}

variable "email_use_tls" {
  type        = string
  description = "Bool in string whether to use email TLS"
  default     = "True"
}

variable "default_from_email" {
  type        = string
  description = "Default `FROM:` email"
  default     = "dev@indigoinnovationsinc.com"
}

variable "DJANGO_SECRET_KEY" {
  type        = string
  description = "Django secret key used in settings file - SENSITIVE, defined in Cloud workspace as a variable"
}

variable "EMAIL_HOST_PASSWORD" {
  type        = string
  description = "Password to login to email host - SENSITIVE, defined in Cloud workspace as variable"
}

variable "AWS_ACCESS_KEY_ID" {
  type        = string
  description = "AWS account access id to login via IAM"
}

variable "AWS_SECRET_ACCESS_KEY" {
  type        = string
  description = "AWS login password"
}

variable "ssl_redirect" {
  type    = string
  default = "False"
}

variable "cors_allowed_regexes" {
  type        = string
  description = "Add additional cors origins here - check settings.base.py CORS_ALLOWED_ORIGIN_REGEXES to see formatting"
  default     = ""
}

variable "allowed_hosts" {
  type        = string
  description = "Add additional cors origins here - check settings.base.py ALLOWED_HOSTS to see formatting"
  default     = ""
}

variable "use_elastic" {
  type    = string
  default = "False"
}

variable "db_name" {
  type        = string
  description = "Defined in Cloud workspace"
}

variable "db_user" {
  type        = string
  description = "Defined in Cloud workspace"
}

variable "db_snapshot_name" {
  type        = string
  description = "Defined in Cloud workspace"
}

# TODO add global maintenance windows? apply immediately?
