terraform {
  cloud {
    organization = "zackcpetersen"
    workspaces {
      name = "Example-Workspace"
    }
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 3.27"
    }
  }

  required_version = ">= 0.14.9"
}

#provider "aws" {
#  profile = "neutron"
#  region  = "us-west-2"
#}

#resource "aws_instance" "app_server" {
#  ami           = "ami-08d70e59c07c61a3a"
#  instance_type = "t2.micro"
#
#  tags = {
#    # variables are pulled from Terraform Cloud
#    Name = var.instance_name
#  }
#}


# TODO create
#  - security groups
#  - s3 buckets
#  - iam users/roles/policies/groups
#  - databases
#  - redis
#  - ECS clusters/services/tasks
#  - ECR
#  - SSL certificates

