variable "name" { type = string }
variable "short_name" { type = string }
variable "account_id" { type = string }
variable "region" { type = string }
variable "cluster" { type = string }
variable "subnets" { type = list(string) }
variable "security_groups" { type = list(string) }
variable "log_group" { type = string }
variable "log_group_arn" { type = string }
variable "image" { type = string }
variable "port" { type = number }
variable "cpu" { type = number }
variable "memory" { type = number }
variable "architecture" { type = string }
variable "desired" { type = number }
variable "spot" { type = bool }
variable "health_command" { type = list(string) }
variable "environment" { type = map(string) }
variable "secrets" { type = map(string) }
variable "secret_kms_arns" { type = list(string) }
variable "registry_secret" { type = string }
variable "user" { type = string }
variable "readonly" { type = bool }
variable "target_arn" { type = string }
variable "namespace" { type = string }
variable "scaling" { type = object({ minimum = number, maximum = number, cpu_target = number }) }
variable "volume" { type = object({ id = string, arn = string, access_point = string, path = string }) }
locals {
  registry_match = regexall("^([0-9]{12})\\.dkr\\.ecr\\.([a-z0-9-]+)\\.amazonaws\\.com/(.+)@sha256:", var.image)
  repositories   = [for m in local.registry_match : "arn:aws:ecr:${m[1]}:${m[0]}:repository/${m[2]}"]
  secret_resources = distinct([for arn in concat(values(var.secrets), var.registry_secret == "" ? [] : [var.registry_secret]) :
  join(":", slice(split(":", arn), 0, 7))])
  assume = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect    = "Allow", Action = "sts:AssumeRole", Principal = { Service = "ecs-tasks.amazonaws.com" },
    Condition = { StringEquals = { "aws:SourceAccount" = var.account_id }, ArnLike = { "aws:SourceArn" = "arn:aws:ecs:${var.region}:${var.account_id}:*" } }
  }] })
}
resource "aws_iam_role" "execution" {
  name               = "${var.name}-execution"
  assume_role_policy = local.assume
}
resource "aws_iam_role" "task" {
  name               = "${var.name}-task"
  assume_role_policy = local.assume
}
resource "aws_iam_role_policy" "execution" {
  role = aws_iam_role.execution.id
  name = "execution"
  policy = jsonencode({ Version = "2012-10-17", Statement = concat(
    [{ Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${var.log_group_arn}:log-stream:${var.short_name}/*" }],
    length(local.repositories) == 0 ? [] : [{ Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" }],
    length(local.repositories) == 0 ? [] : [{ Effect = "Allow", Action = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"], Resource = local.repositories }],
    length(local.secret_resources) == 0 ? [] : [{ Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = local.secret_resources }],
    length(var.secret_kms_arns) == 0 ? [] : [{ Effect = "Allow", Action = "kms:Decrypt", Resource = var.secret_kms_arns }]
  ) })
}
resource "aws_iam_role_policy" "volume" {
  count = var.volume == null ? 0 : 1
  role  = aws_iam_role.task.id
  name  = "mount"
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect    = "Allow", Action = ["elasticfilesystem:ClientMount", "elasticfilesystem:ClientWrite"], Resource = var.volume.arn,
    Condition = { StringEquals = { "elasticfilesystem:AccessPointArn" = "arn:aws:elasticfilesystem:${var.region}:${var.account_id}:access-point/${var.volume.access_point}" } }
  }] })
}
resource "aws_ecs_task_definition" "app" {
  family                   = var.name
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = tostring(var.cpu)
  memory                   = tostring(var.memory)
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn
  skip_destroy             = true
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = var.architecture
  }
  container_definitions = jsonencode([merge({
    name             = "app", essential = true, image = var.image, user = var.user, readonlyRootFilesystem = var.readonly,
    portMappings     = [{ name = "http", containerPort = var.port, protocol = "tcp" }],
    healthCheck      = { command = var.health_command, interval = 30, timeout = 5, retries = 3, startPeriod = 30 },
    environment      = [for name, value in var.environment : { name = name, value = value }],
    secrets          = [for name, value in var.secrets : { name = name, valueFrom = value }],
    logConfiguration = { logDriver = "awslogs", options = { "awslogs-group" = var.log_group, "awslogs-region" = var.region, "awslogs-stream-prefix" = var.short_name } },
    mountPoints      = var.volume == null ? [] : [{ sourceVolume = "persistent", containerPath = var.volume.path, readOnly = false }],
    stopTimeout      = 45
  }, var.registry_secret == "" ? {} : { repositoryCredentials = { credentialsParameter = var.registry_secret } })])
  dynamic "volume" {
    for_each = var.volume == null ? [] : [var.volume]
    content {
      name = "persistent"
      efs_volume_configuration {
        file_system_id     = volume.value.id
        transit_encryption = "ENABLED"
        authorization_config {
          access_point_id = volume.value.access_point
          iam             = "ENABLED"
        }
      }
    }
  }
  lifecycle {
    precondition {
      condition     = can(regex("@sha256:[0-9a-f]{64}$", var.image))
      error_message = "Pin every ECS image to an immutable sha256 digest."
    }
  }
}
resource "aws_ecs_service" "fixed" {
  count                             = var.scaling == null ? 1 : 0
  name                              = var.short_name
  cluster                           = var.cluster
  task_definition                   = aws_ecs_task_definition.app.arn
  desired_count                     = var.desired
  platform_version                  = "LATEST"
  enable_execute_command            = false
  propagate_tags                    = "TASK_DEFINITION"
  wait_for_steady_state             = true
  health_check_grace_period_seconds = var.target_arn == null ? null : 45
  capacity_provider_strategy {
    capacity_provider = var.spot ? "FARGATE_SPOT" : "FARGATE"
    weight            = 1
  }
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
  network_configuration {
    subnets          = var.subnets
    security_groups  = var.security_groups
    assign_public_ip = false
  }
  dynamic "load_balancer" {
    for_each = var.target_arn == null ? [] : [var.target_arn]
    content {
      target_group_arn = load_balancer.value
      container_name   = "app"
      container_port   = var.port
    }
  }
  dynamic "service_connect_configuration" {
    for_each = var.namespace == null ? [] : [var.namespace]
    content {
      enabled   = true
      namespace = service_connect_configuration.value
      service {
        port_name      = "http"
        discovery_name = var.short_name
        client_alias {
          port     = var.port
          dns_name = var.short_name
        }
      }
    }
  }
  depends_on = [aws_iam_role_policy.execution, aws_iam_role_policy.volume]
}
resource "aws_ecs_service" "scaled" {
  count                             = var.scaling != null ? 1 : 0
  name                              = var.short_name
  cluster                           = var.cluster
  task_definition                   = aws_ecs_task_definition.app.arn
  desired_count                     = var.desired
  platform_version                  = "LATEST"
  enable_execute_command            = false
  propagate_tags                    = "TASK_DEFINITION"
  wait_for_steady_state             = true
  health_check_grace_period_seconds = var.target_arn == null ? null : 45
  capacity_provider_strategy {
    capacity_provider = var.spot ? "FARGATE_SPOT" : "FARGATE"
    weight            = 1
  }
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }
  network_configuration {
    subnets          = var.subnets
    security_groups  = var.security_groups
    assign_public_ip = false
  }
  dynamic "load_balancer" {
    for_each = var.target_arn == null ? [] : [var.target_arn]
    content {
      target_group_arn = load_balancer.value
      container_name   = "app"
      container_port   = var.port
    }
  }
  dynamic "service_connect_configuration" {
    for_each = var.namespace == null ? [] : [var.namespace]
    content {
      enabled   = true
      namespace = service_connect_configuration.value
      service {
        port_name      = "http"
        discovery_name = var.short_name
        client_alias {
          port     = var.port
          dns_name = var.short_name
        }
      }
    }
  }
  lifecycle { ignore_changes = [desired_count] }
  depends_on = [aws_iam_role_policy.execution, aws_iam_role_policy.volume]
}

resource "aws_appautoscaling_target" "ecs" {
  count              = var.scaling == null ? 0 : 1
  min_capacity       = var.scaling.minimum
  max_capacity       = var.scaling.maximum
  resource_id        = "service/${var.cluster}/${aws_ecs_service.scaled[0].name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}
resource "aws_appautoscaling_policy" "cpu" {
  count              = var.scaling == null ? 0 : 1
  name               = "${var.name}-cpu"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.ecs[0].resource_id
  scalable_dimension = aws_appautoscaling_target.ecs[0].scalable_dimension
  service_namespace  = aws_appautoscaling_target.ecs[0].service_namespace
  target_tracking_scaling_policy_configuration {
    target_value       = var.scaling.cpu_target
    scale_in_cooldown  = 90
    scale_out_cooldown = 60
    predefined_metric_specification { predefined_metric_type = "ECSServiceAverageCPUUtilization" }
  }
}
output "task" { value = aws_ecs_task_definition.app.arn }
