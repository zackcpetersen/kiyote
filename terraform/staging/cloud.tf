terraform {
  cloud {
    organization = "kiyote"

    workspaces {
      name = "staging"
    }
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 4.12.0"
    }
  }

  required_version = ">= 1.1.8"
}
