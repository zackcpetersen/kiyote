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

variable "elastic_node_type" {
  type = string
}

variable "elastic_replication_nodes" {
  type = number
}

variable "elasticache_sg_id" {
  type = string
}

variable "elasticache_subnet_group_name" {
  type = string
}
