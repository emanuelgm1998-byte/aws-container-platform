variable "foundation" {
  type = object({
    account_id  = string, region = string, name = string, vpc_id = string,
    app_subnets = list(string), edge_subnets = list(string), cluster = string, task_sg = string,
    log_group   = string, log_group_arn = string, registries = map(string), spot = bool, namespace = optional(string)
  })
}
variable "data_contract" {
  type    = object({ account_id = string, region = string, name = string, filesystem = optional(string), filesystem_arn = optional(string), access_point = optional(string) })
  default = null
}
variable "alb" {
  type = object({
    mode    = string, certificate_arn = string, cidrs = list(string), logging_bucket = string,
    waf_arn = string, zone_id = string, dns_name = string, redirect_http = bool
  })
}
variable "services" {
  type = map(object({
    image           = string, port = number, cpu = number, memory = number, architecture = string, desired = number,
    health_command  = list(string), health_path = string, environment = map(string), secrets = map(string),
    secret_kms_arns = list(string), registry_secret = string, user = string, readonly = bool, spot = bool,
    discover        = bool, mount_path = string,
    route           = optional(object({ priority = number, hosts = list(string), paths = list(string) })),
    scaling         = optional(object({ minimum = number, maximum = number, cpu_target = number }))
  }))
}
variable "alarm_topics" { type = list(string) }
locals {
  routed        = { for name, service in var.services : name => service if service.route != null }
  alb_enabled   = length(local.routed) > 0
  tls           = var.alb.certificate_arn != ""
  external      = contains(["public", "demo"], var.alb.mode)
  listener_port = local.tls ? 443 : 80
  connect_ports = { for name, service in var.services : name => service.port if service.discover }
}
resource "terraform_data" "contract" {
  lifecycle {
    precondition {
      condition     = var.foundation.account_id == var.account_id && var.foundation.region == var.region && var.foundation.name == var.name
      error_message = "The foundation contract does not match the runtime identity."
    }
    precondition {
      condition     = var.data_contract == null ? true : var.data_contract.account_id == var.account_id && var.data_contract.region == var.region && var.data_contract.name == var.name
      error_message = "The data contract does not match the runtime identity."
    }
    precondition {
      condition     = !local.alb_enabled || (var.alb.mode != "off" && (var.alb.mode != "public" || local.tls) && (!local.external || length(var.foundation.edge_subnets) >= 2))
      error_message = "Routes need an ALB; public HTTPS also needs ACM and edge subnets."
    }
  }
}
resource "aws_security_group" "service" {
  for_each    = var.services
  vpc_id      = var.foundation.vpc_id
  name        = "${var.name}-${each.key}"
  description = "Per-service inbound access"
}
resource "aws_security_group" "alb" {
  count       = local.alb_enabled ? 1 : 0
  vpc_id      = var.foundation.vpc_id
  name        = "${var.name}-edge"
  description = "ALB listener traffic"
}
resource "aws_vpc_security_group_ingress_rule" "clients" {
  for_each          = local.alb_enabled ? { for pair in setproduct(var.alb.cidrs, var.alb.redirect_http && local.tls ? [443, 80] : [local.listener_port]) : "${pair[0]}:${pair[1]}" => pair } : {}
  security_group_id = aws_security_group.alb[0].id
  cidr_ipv4         = each.value[0]
  ip_protocol       = "tcp"
  from_port         = each.value[1]
  to_port           = each.value[1]
  description       = "Explicitly configured client network"
}
resource "aws_vpc_security_group_ingress_rule" "targets" {
  for_each                     = local.routed
  security_group_id            = aws_security_group.service[each.key].id
  referenced_security_group_id = aws_security_group.alb[0].id
  ip_protocol                  = "tcp"
  from_port                    = each.value.port
  to_port                      = each.value.port
  description                  = "Traffic from the platform ALB"
}
resource "aws_vpc_security_group_egress_rule" "targets" {
  for_each                     = local.routed
  security_group_id            = aws_security_group.alb[0].id
  referenced_security_group_id = aws_security_group.service[each.key].id
  ip_protocol                  = "tcp"
  from_port                    = each.value.port
  to_port                      = each.value.port
  description                  = "Traffic to the selected service"
}
resource "aws_vpc_security_group_ingress_rule" "connect" {
  for_each                     = local.connect_ports
  security_group_id            = aws_security_group.service[each.key].id
  referenced_security_group_id = var.foundation.task_sg
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
  description                  = "Application service discovery traffic"
}
resource "aws_vpc_security_group_egress_rule" "connect" {
  for_each                     = local.connect_ports
  security_group_id            = var.foundation.task_sg
  referenced_security_group_id = aws_security_group.service[each.key].id
  ip_protocol                  = "tcp"
  from_port                    = each.value
  to_port                      = each.value
  description                  = "Application service discovery traffic"
}
resource "aws_lb" "this" {
  count                      = local.alb_enabled ? 1 : 0
  name                       = var.name
  internal                   = !local.external
  load_balancer_type         = "application"
  subnets                    = local.external ? var.foundation.edge_subnets : var.foundation.app_subnets
  security_groups            = [aws_security_group.alb[0].id]
  drop_invalid_header_fields = true
  enable_deletion_protection = true
  access_logs {
    bucket  = var.alb.logging_bucket
    prefix  = var.name
    enabled = true
  }
  depends_on = [terraform_data.contract]
}
resource "aws_wafv2_web_acl_association" "this" {
  count        = local.alb_enabled && var.alb.waf_arn != "" ? 1 : 0
  resource_arn = aws_lb.this[0].arn
  web_acl_arn  = var.alb.waf_arn
}
resource "aws_route53_record" "alias" {
  count   = local.alb_enabled && var.alb.zone_id != "" ? 1 : 0
  zone_id = var.alb.zone_id
  name    = var.alb.dns_name
  type    = "A"
  alias {
    name                   = aws_lb.this[0].dns_name
    zone_id                = aws_lb.this[0].zone_id
    evaluate_target_health = true
  }
}
resource "aws_lb_target_group" "app" {
  for_each    = local.routed
  name_prefix = "cap-"
  port        = each.value.port
  protocol    = "HTTP"
  target_type = "ip"
  vpc_id      = var.foundation.vpc_id
  health_check {
    path    = each.value.health_path
    matcher = "200"
  }
  lifecycle { create_before_destroy = true }
}
resource "aws_lb_listener" "application" {
  count             = local.alb_enabled ? 1 : 0
  load_balancer_arn = aws_lb.this[0].arn
  port              = local.listener_port
  protocol          = local.tls ? "HTTPS" : "HTTP"
  certificate_arn   = local.tls ? var.alb.certificate_arn : null
  ssl_policy        = local.tls ? "ELBSecurityPolicy-TLS13-1-2-2021-06" : null
  default_action {
    type = "fixed-response"
    fixed_response {
      content_type = "text/plain"
      status_code  = "404"
      message_body = "Route not configured"
    }
  }
}
resource "aws_lb_listener" "redirect" {
  count             = local.alb_enabled && local.tls && var.alb.redirect_http ? 1 : 0
  load_balancer_arn = aws_lb.this[0].arn
  port              = 80
  protocol          = "HTTP"
  default_action {
    type = "redirect"
    redirect {
      port        = "443"
      protocol    = "HTTPS"
      status_code = "HTTP_301"
    }
  }
}
resource "aws_lb_listener_rule" "app" {
  for_each     = local.routed
  listener_arn = aws_lb_listener.application[0].arn
  priority     = each.value.route.priority
  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app[each.key].arn
  }
  dynamic "condition" {
    for_each = length(each.value.route.paths) == 0 ? [] : [each.value.route.paths]
    content {
      path_pattern { values = condition.value }
    }
  }
  dynamic "condition" {
    for_each = length(each.value.route.hosts) == 0 ? [] : [each.value.route.hosts]
    content {
      host_header { values = condition.value }
    }
  }
}
module "service" {
  for_each        = var.services
  source          = "../../modules/service"
  name            = "${var.name}-${each.key}"
  short_name      = each.key
  account_id      = var.account_id
  region          = var.region
  cluster         = var.foundation.cluster
  subnets         = var.foundation.app_subnets
  security_groups = [aws_security_group.service[each.key].id, var.foundation.task_sg]
  log_group       = var.foundation.log_group
  log_group_arn   = var.foundation.log_group_arn
  image           = each.value.image
  port            = each.value.port
  cpu             = each.value.cpu
  memory          = each.value.memory
  architecture    = each.value.architecture
  desired         = each.value.desired
  spot            = each.value.spot
  health_command  = each.value.health_command
  environment     = each.value.environment
  secrets         = each.value.secrets
  secret_kms_arns = each.value.secret_kms_arns
  registry_secret = each.value.registry_secret
  user            = each.value.user
  readonly        = each.value.readonly
  target_arn      = try(aws_lb_target_group.app[each.key].arn, null)
  namespace       = each.value.discover ? var.foundation.namespace : null
  scaling         = each.value.scaling
  volume = each.value.mount_path == "" ? null : {
    id = var.data_contract.filesystem, arn = var.data_contract.filesystem_arn, access_point = var.data_contract.access_point, path = each.value.mount_path
  }
  depends_on = [terraform_data.contract, aws_lb_listener_rule.app]
}
resource "aws_cloudwatch_metric_alarm" "service" {
  for_each            = length(var.alarm_topics) == 0 ? {} : { for pair in setproduct(keys(var.services), ["CPUUtilization", "MemoryUtilization"]) : "${pair[0]}:${pair[1]}" => pair }
  alarm_name          = "${var.name}-${each.value[0]}-${each.value[1]}"
  alarm_description   = "Sustained ECS resource utilization"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 3
  period              = 60
  metric_name         = each.value[1]
  namespace           = "AWS/ECS"
  statistic           = "Average"
  threshold           = 80
  dimensions          = { ClusterName = var.foundation.cluster, ServiceName = each.value[0] }
  alarm_actions       = var.alarm_topics
  treat_missing_data  = "missing"
}
resource "aws_cloudwatch_metric_alarm" "targets" {
  for_each            = length(var.alarm_topics) == 0 ? {} : local.routed
  alarm_name          = "${var.name}-${each.key}-healthy"
  alarm_description   = "No healthy targets available"
  comparison_operator = "LessThanThreshold"
  evaluation_periods  = 3
  period              = 60
  metric_name         = "HealthyHostCount"
  namespace           = "AWS/ApplicationELB"
  statistic           = "Minimum"
  threshold           = 1
  dimensions          = { LoadBalancer = aws_lb.this[0].arn_suffix, TargetGroup = aws_lb_target_group.app[each.key].arn_suffix }
  alarm_actions       = var.alarm_topics
  treat_missing_data  = "missing"
}
output "endpoint" { value = try(aws_lb.this[0].dns_name, null) }
output "tasks" { value = { for name, app in module.service : name => app.task } }
