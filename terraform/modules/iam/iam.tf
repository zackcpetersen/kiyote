data "aws_partition" "current" {}

# create admin group
resource "aws_iam_group" "admins" {
  name = "admins"
  tags = var.tags
}

# attach AWS managed AdministratorAccess policy to admin group
#  WARNING - running `terraform destroy` will remove admin access 
#   for ALL users/groups/roles, not just those managed in terraform
resource "aws_iam_policy_attachment" "admins-attach" {
  name       = "admins-attach"
  groups     = [aws_iam_group.admins.name]
  policy_arn = "arn:aws:iam::aws:policy/AdministratorAccess"
}

# add users
resource "aws_iam_user" "users" {
  count = length(var.users)
  name  = lower(var.users[count.index])
  tags  = var.tags
}

# add users to group
resource "aws_iam_group_membership" "admins-users" {
  name  = "admins-users"
  users = var.users
  group = aws_iam_group.admins.name
}

# role for ecs task execution
resource "aws_iam_role" "ECSTaskExecutionRole" {
  name = "${var.name}ECSTaskExecutionRole"
  tags = var.tags

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com" # ecs.amazonaws.com
        }
      },
    ]
  })
}

# custom KMS decrypt policy
resource "aws_iam_policy" "kms_decrypt" {
  name        = "KMSDecrypt"
  description = "Used to decrypt KMS keys"
  tags        = var.tags
  policy = jsonencode({
    "Version" : "2012-10-17",
    "Statement" : [
      {
        "Sid" : "VisualEditor0",
        "Effect" : "Allow",
        "Action" : [
          "kms:Decrypt"
        ],
        "Resource" : "*"
      }
    ]
    }
  )
}


# attach policies to ECS role
resource "aws_iam_role_policy_attachment" "ecs_task_execution" {
  role       = aws_iam_role.ECSTaskExecutionRole.id
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}
resource "aws_iam_role_policy_attachment" "ssm_read_only" {
  role       = aws_iam_role.ECSTaskExecutionRole.id
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/AmazonSSMReadOnlyAccess"
}
resource "aws_iam_role_policy_attachment" "kms_decrypt" {
  role       = aws_iam_role.ECSTaskExecutionRole.id
  policy_arn = aws_iam_policy.kms_decrypt.arn
}


# output to be used as variable in ECS module
output "ecs_task_execution_role" {
  description = "Task execution role for Neutron ECS tasks"
  value       = aws_iam_role.ECSTaskExecutionRole.arn
}

output "iam_users" {
  value = aws_iam_user.users[*].name
}
