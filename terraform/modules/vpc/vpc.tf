# Create VPC
module "vpc" {
  source = "terraform-aws-modules/vpc/aws"

  name = "vpc-${var.env}"
  cidr = "10.0.0.0/16"

  azs                 = ["${var.aws_region}a", "${var.aws_region}b", "${var.aws_region}c"]
  private_subnets     = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets      = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
  elasticache_subnets = ["10.0.31.0/24", "10.0.32.0/24"]

  elasticache_subnet_group_name = "${var.name}-${var.env}-redis-subnet"


  enable_nat_gateway = false
  enable_vpn_gateway = true

  tags = var.tags
}

# Create security group for RDS
resource "aws_security_group" "db_sg" {
  name        = "${var.name}_db_sg_${var.env}"
  description = "Allows incoming traffic from the VPC into port ${var.db_port}"
  vpc_id      = module.vpc.vpc_id

  ingress {
    description = "Allow traffic from private subnets into database"
    from_port   = var.db_port
    to_port     = var.db_port
    protocol    = "tcp"
    cidr_blocks = module.vpc.private_subnets_cidr_blocks[*]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = var.tags
}

# Create security group for ElastiCache
resource "aws_security_group" "elasticache_sg" {
  name        = "${var.env}-elasticache-sg"
  description = "Allow incoming traffic to port ${var.elasticache_port} from private VPC CIDR blocks"
  vpc_id      = module.vpc.vpc_id

  ingress {
    from_port   = var.elasticache_port
    to_port     = var.elasticache_port
    protocol    = "tcp"
    cidr_blocks = [for block in module.vpc.private_subnets_cidr_blocks : block]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = var.tags
}

# Create security group for OpenSearch
resource "aws_security_group" "opensearch_sg" {
  name        = "${var.env}-opensearch-sg"
  description = "Allow incoming traffic to port ${var.opensearch_port} from private VPC CIDR blocks"
  vpc_id      = module.vpc.vpc_id

  ingress {
    from_port   = var.opensearch_port
    to_port     = var.opensearch_port
    protocol    = "tcp"
    cidr_blocks = module.vpc.private_subnets_cidr_blocks[*]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = var.tags
}


# outputs for variables in other modules
output "vpc_id" {
  description = "The ID of the VPC"
  value       = module.vpc.vpc_id
}
output "private_subnets" {
  description = "List of IDs of private subnets"
  value       = module.vpc.private_subnets
}
output "public_subnets" {
  description = "List of IDs of public subnets"
  value       = module.vpc.public_subnets
}
output "elasticache_sg_id" {
  value = aws_security_group.elasticache_sg.id
}
output "elasticache_subnet_group_name" {
  value = module.vpc.elasticache_subnet_group_name
}
output "opensearch_sg_id" {
  value = aws_security_group.opensearch_sg.id
}

output "rds_sg_id" {
  value = aws_security_group.db_sg.id
}
