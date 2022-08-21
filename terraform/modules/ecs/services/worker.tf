data "aws_ecr_image" "worker" {
  repository_name = var.ecr_worker_repo_name
  image_tag = var.latest_tag
}

data "aws_ecr_repository" "worker" {
  name = var.ecr_worker_repo_name
}

# create task definition
# TODOS
#  - update DEBUG to False
#  - set SECURE_SSL_REDIRECT to True
resource "aws_ecs_task_definition" "worker" {
  family                   = "${var.name}-worker"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 1024
  memory                   = 2048
  execution_role_arn       = var.ecs_task_execution_role
  task_role_arn            = var.ecs_task_execution_role
  tags                     = var.tags
  container_definitions = jsonencode([
    {
      "logConfiguration" : {
        "logDriver" : "awslogs",
        "options" : {
          "awslogs-group" : aws_cloudwatch_log_group.ecs_logs.name,
          "awslogs-region" : var.aws_region,
          "awslogs-stream-prefix" : "ecs"
        }
      },
      "cpu" : 768,
      "environment" : [
        {
          "name" : "DEBUG",
          "value" : var.debug
        },
        {
          "name" : "ENV",
          "value" : var.env
        },
        {
          "name" : "DJANGO_SETTINGS_MODULE",
          "value" : "${var.github_repo}.settings.docker"
        },
        {
          "name" : "SECURE_SSL_REDIRECT",
          "value" : "False"
        },
        {
          "name" : "CORS_ALLOWED_ORIGIN_REGEXES",
          "value" : "^http://*.com$" # TODO add domains regex here - see base.py for examples
        },
        {
          "name" : "ALLOWED_HOSTS",
          "value" : "*" # TODO add domains regex here - see base.py for examples
        },
        {
          "name" : "EMAIL_HOST",
          "value" : var.email_host
        },
        {
          "name" : "EMAIL_PORT",
          "value" : tostring(var.email_port)
        },
        {
          "name" : "EMAIL_HOST_USER",
          "value" : var.email_host_user
        },
        {
          "name" : "EMAIL_USE_TLS",
          "value" : var.email_use_tls
        },
        {
          "name" : "DEFAULT_FROM_EMAIL",
          "value" : var.default_from_email
        },
        {
          "name" : "CELERY_TASK_ALWAYS_EAGER",
          "value" : "True"
        },
        {
          "name" : "USE_ELASTIC",
          "value" : "False"
        },
        {
          "name" : "DEFAULT_FILE_STORAGE",
          "value" : "${var.github_repo}.storage_backends.PublicMediaStorage"
        },
        {
          "name" : "STATICFILES_STORAGE",
          "value" : "${var.github_repo}.storage_backends.StaticStorage"
        },
        {
          "name" : "USE_S3",
          "value" : "True"
        },
        {
          "name" : "AWS_STORAGE_BUCKET_NAME",
          "value" : var.s3_static_bucket_name
        },
        {
          "name" : "AWS_QUERYSTRING_AUTH",
          "value" : "False"
        },
        {
          "name" : "DB_PORT",
          "value" : tostring(var.db_port)
        },
        {
          "name" : "DB_USER",
          "value" : var.db_user
        },
        {
          "name" : "DB_NAME",
          "value" : var.db_name
        },
        {
          "name" : "DB_HOST",
          "value" : var.db_host
        },
        {
          "name" : "REDIS_HOST",
          "value" : var.redis_primary_endpoint
        },
        {
          "name" : "CELERY_RESULT_BACKEND",
          "VALUE" : "redis://${var.redis_primary_endpoint}:${var.redis_port}/2"
        },
        {
          "name" : "CELERY_BROKER_URL",
          "value" : "redis://${var.redis_primary_endpoint}:${var.redis_port}/1"
        },
        {
          "name" : "ELASTIC_SEARCH_URL",
          "value" : var.opensearch_endpoint
        },
      ],
      "mountPoints" : [],
      "secrets" : [
        {
          "valueFrom" : aws_ssm_parameter.django_secret_key.arn,
          "name" : reverse(split("/", aws_ssm_parameter.django_secret_key.name))[0]
        },
        {
          "valueFrom" : data.aws_ssm_parameter.db_password.arn,
          "name" : reverse(split("/", data.aws_ssm_parameter.db_password.name))[0]
        },
        {
          "valueFrom" : aws_ssm_parameter.aws_access_key_id.arn,
          "name" : reverse(split("/", aws_ssm_parameter.aws_access_key_id.name))[0]
        },
        {
          "valueFrom" : aws_ssm_parameter.aws_secret_access_key.arn,
          "name" : reverse(split("/", aws_ssm_parameter.aws_secret_access_key.name))[0]
        },
        {
          "valueFrom" : aws_ssm_parameter.email_host_password.arn,
          "name" : reverse(split("/", aws_ssm_parameter.email_host_password.name))[0]
        }
      ],
      "memoryReservation" : 1792,
      "volumesFrom" : [],
      "image" : "${data.aws_ecr_repository.worker.repository_url}:${var.latest_tag}@${data.aws_ecr_image.worker.image_digest}",
      "healthCheck" : {
        "retries" : 3,
        "command" : [
          "CMD-SHELL",
          "python manage.py check"
        ],
        "timeout" : 5,
        "interval" : 30
      },
      "essential" : true,
      "links" : [],
      "dockerLabels" : {
        "name" : "${var.name}_worker-${var.env}",
        "env" : var.env
      },
      "name" : "${var.name}_worker"
    }
    ],
  )
}

# ECS service
resource "aws_ecs_service" "ecs_worker" {
  name            = "${var.name}_worker"
  cluster         = var.cluster_id
  task_definition = aws_ecs_task_definition.worker.arn
  desired_count   = 1
  depends_on      = [var.ecs_task_execution_role]
  launch_type     = "FARGATE"
  # wait_for_steady_state = true  # TODO
  force_new_deployment = true
  tags = var.tags

  network_configuration {
    subnets          = var.private_subnets
    security_groups  = [aws_security_group.ecs_api_lb_sg.id]
    assign_public_ip = true
  }

  lifecycle {
    ignore_changes = [desired_count]
  }

  deployment_maximum_percent         = 100
  deployment_minimum_healthy_percent = 0
}

# Add Application Autoscaling for ECS Service
resource "aws_appautoscaling_target" "worker_scaling_target" {
  max_capacity       = 5
  min_capacity       = 1
  resource_id        = "service/${var.cluster_name}/${aws_ecs_service.ecs_worker.name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

resource "aws_appautoscaling_policy" "worker_scaling_policy" {
  name               = "scale-up-70"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.worker_scaling_target.resource_id
  scalable_dimension = aws_appautoscaling_target.worker_scaling_target.scalable_dimension
  service_namespace  = aws_appautoscaling_target.worker_scaling_target.service_namespace

  target_tracking_scaling_policy_configuration {
    target_value       = 70
    scale_out_cooldown = 300
    scale_in_cooldown  = 300

    customized_metric_specification {
      metric_name = "ECSServiceAverageCPUUtilization"
      namespace = "ECSCPUAutoScaling"
      statistic = "Average"
      unit = "Percent"
    }
  }
}
