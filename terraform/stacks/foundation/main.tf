variable "network" {
  type = object({
    cidr                 = string
    azs                  = list(string)
    connectivity         = string
    enable_public        = bool
    flow_logs_bucket_arn = string
    existing = optional(object({
      vpc_id = string, app = list(string), data = list(string), edge = list(string)
    }))
  })
}
variable "registries" { type = map(string) }
variable "log_kms_arn" { type = string }
variable "registry_kms_arn" {
  type    = string
  default = ""
}
variable "log_retention" { type = number }
variable "container_insights" { type = bool }
variable "enable_service_connect" { type = bool }
variable "enable_spot" { type = bool }
variable "github" {
  type = object({
    repository        = string, branch = string, environment = string, boundary_arn = string,
    existing_oidc_arn = string, plan_policy_arn = string, deploy_policy_arn = string
  })
  default = null
}
module "network" {
  count                = var.network.existing == null ? 1 : 0
  source               = "../../modules/network"
  name                 = var.name
  cidr                 = var.network.cidr
  azs                  = var.network.azs
  connectivity         = var.network.connectivity
  enable_public        = var.network.enable_public
  flow_logs_bucket_arn = var.network.flow_logs_bucket_arn
}
locals {
  vpc                = var.network.existing == null ? module.network[0].vpc_id : var.network.existing.vpc_id
  app                = var.network.existing == null ? module.network[0].app : var.network.existing.app
  data               = var.network.existing == null ? module.network[0].data : var.network.existing.data
  edge               = var.network.existing == null ? module.network[0].edge : var.network.existing.edge
  endpoints          = var.network.connectivity == "endpoints" && var.network.existing == null
  managed_registries = { for name, uri in var.registries : name => uri if uri == "" }
  registries         = { for name, uri in var.registries : name => uri == "" ? aws_ecr_repository.app[name].repository_url : uri }
}
resource "aws_security_group" "tasks" {
  name        = "${var.name}-tasks"
  description = "Private Fargate task traffic"
  vpc_id      = local.vpc
}
resource "aws_vpc_security_group_egress_rule" "https" {
  security_group_id = aws_security_group.tasks.id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  cidr_ipv4         = "0.0.0.0/0"
  description       = "TLS only, route controls determine reachable destinations"
}
resource "aws_security_group" "endpoints" {
  count       = local.endpoints ? 1 : 0
  name        = "${var.name}-endpoints"
  description = "TLS interface endpoint ingress restricted to task ENIs"
  vpc_id      = local.vpc
}
resource "aws_vpc_security_group_ingress_rule" "endpoints" {
  count                        = local.endpoints ? 1 : 0
  security_group_id            = aws_security_group.endpoints[0].id
  referenced_security_group_id = aws_security_group.tasks.id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  description                  = "TLS from platform tasks"
}
resource "aws_vpc_endpoint" "private" {
  for_each            = local.endpoints ? toset(["ecr.api", "ecr.dkr", "logs", "secretsmanager"]) : toset([])
  vpc_id              = local.vpc
  service_name        = "com.amazonaws.${var.region}.${each.key}"
  vpc_endpoint_type   = "Interface"
  subnet_ids          = local.app
  security_group_ids  = [aws_security_group.endpoints[0].id]
  private_dns_enabled = true
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect    = "Allow", Principal = "*", Resource = "*", Action = "${split(".", each.key)[0]}:*",
    Condition = { StringEquals = { "aws:PrincipalAccount" = var.account_id } }
  }] })
}
resource "aws_vpc_endpoint" "s3" {
  count             = local.endpoints ? 1 : 0
  vpc_id            = local.vpc
  service_name      = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = module.network[0].app_routes
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect   = "Allow", Principal = "*", Action = "s3:GetObject",
    Resource = "arn:aws:s3:::prod-${var.region}-starport-layer-bucket/*"
  }] })
}
resource "aws_ecs_cluster" "this" {
  name = var.name
  setting {
    name  = "containerInsights"
    value = var.container_insights ? "enabled" : "disabled"
  }
  dynamic "service_connect_defaults" {
    for_each = var.enable_service_connect ? [1] : []
    content { namespace = aws_service_discovery_http_namespace.connect[0].arn }
  }
}
resource "aws_service_discovery_http_namespace" "connect" {
  count = var.enable_service_connect ? 1 : 0
  name  = var.name
}
resource "aws_ecs_cluster_capacity_providers" "this" {
  cluster_name       = aws_ecs_cluster.this.name
  capacity_providers = var.enable_spot ? ["FARGATE", "FARGATE_SPOT"] : ["FARGATE"]
}
resource "aws_ecr_repository" "app" {
  for_each             = local.managed_registries
  name                 = "${var.name}/${each.key}"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = false
  encryption_configuration {
    encryption_type = var.registry_kms_arn == "" ? "AES256" : "KMS"
    kms_key         = var.registry_kms_arn == "" ? null : var.registry_kms_arn
  }
  image_scanning_configuration { scan_on_push = true }
}
resource "aws_cloudwatch_log_group" "application" {
  name              = "/ecs/${var.name}"
  retention_in_days = var.log_retention
  kms_key_id        = var.log_kms_arn
}
output "contract" {
  value = {
    account_id    = var.account_id, region = var.region, name = var.name,
    vpc_id        = local.vpc, app_subnets = local.app, data_subnets = local.data, edge_subnets = local.edge,
    task_sg       = aws_security_group.tasks.id, cluster = aws_ecs_cluster.this.name,
    cluster_arn   = aws_ecs_cluster.this.arn, log_group = aws_cloudwatch_log_group.application.name,
    log_group_arn = aws_cloudwatch_log_group.application.arn, registries = local.registries,
    spot          = var.enable_spot, namespace = try(aws_service_discovery_http_namespace.connect[0].arn, null)
  }
}
