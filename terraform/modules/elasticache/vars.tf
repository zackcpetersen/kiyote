variable "name" {
  type = string
}

variable "env" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "tags" {
  type = map(any)
}

variable "elasticache_node_type" {
  type = string
}

variable "elasticache_replication_nodes" {
  type = number
}

variable "elasticache_sg_id" {
  type = string
}

variable "elasticache_subnet_group_name" {
  type = string
}

variable "elasticache_port" {
  type = number
}
