variable "env" {
  type = string
}

variable "name" {
  type = string
}

variable "tags" {
  type = map(string)
}

variable "aws_region" {
  type = string
}

variable "private_subnets" {
  type = list(string)
}

//variable "opensearch_sg_id" {
//  type = string
//}

//variable "opensearch_engine_type" {
//  type = string
//}
//
//variable "opensearch_nodes" {
//  type = number
//}
//variable "opensearch_service_linked_role" {
//  type = string
//}
