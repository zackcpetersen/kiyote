# create subnet group with private subnets
resource "aws_db_subnet_group" "main" {
  name       = "main"
  subnet_ids = var.private_subnets

  tags = var.tags
}

# create db security group with access to db_port
resource "aws_security_group" "db_sg" {
  name        = "${var.name}_db_sg_${var.env}"
  description = "Allows incoming traffic from the VPC into port ${var.db_port}"
  vpc_id      = var.vpc_id

  ingress {
    description = "Allow traffic from private subnets into database"
    from_port   = var.db_port
    to_port     = var.db_port
    protocol    = "tcp"
    cidr_blocks = var.private_cidr_blocks
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = var.tags
}

# generate random password for db
resource "random_password" "db_password" {
  length = 32
}

# create db
resource "aws_db_instance" "main_db" {
  allocated_storage          = var.db_allocated_storage
  max_allocated_storage      = var.db_max_storage
  engine                     = "postgres"
  engine_version             = "12.8" # TODO upgrade to 13?
  instance_class             = var.db_instance_class
  identifier                 = "${var.name}-${var.env}-db"
  db_name                    = var.name
  username                   = var.name
  password                   = random_password.db_password.result
  port                       = var.db_port
  parameter_group_name       = "default.postgres12" # TODO upgrade to 13?
  auto_minor_version_upgrade = true
  backup_retention_period    = 0 # TODO 30
  db_subnet_group_name       = aws_db_subnet_group.main.name
  vpc_security_group_ids     = [aws_security_group.db_sg.id]
  deletion_protection        = false # TODO true
  skip_final_snapshot        = true  # TODO false
  apply_immediately          = false # TODO false
  #   enabled_cloudwatch_logs_exports = true
  #   multi_az = true
  # performance_insights_enabled = true
  tags = var.tags
}


# outputs for use in ECS module
output "db_name" {
  value = aws_db_instance.main_db.name
}

output "db_user" {
  value = aws_db_instance.main_db.username
}

output "db_password" {
  value     = random_password.db_password.result
  sensitive = true
}

output "db_host" {
  value     = aws_db_instance.main_db.address
}

output "db_port" {
  value = aws_db_instance.main_db.port
}
