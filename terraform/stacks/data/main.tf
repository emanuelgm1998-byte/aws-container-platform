variable "foundation" {
  type = object({ account_id = string, region = string, name = string, vpc_id = string, data_subnets = list(string), task_sg = string })
}
variable "kms_arn" { type = string }
variable "enable_rds" { type = bool }
variable "enable_efs" { type = bool }
variable "multi_az" { type = bool }
variable "db_class" { type = string }
variable "backup_days" { type = number }
variable "backup" {
  type    = object({ role_arn = string, vault_name = string, retention_days = number })
  default = null
}
resource "aws_security_group" "data" {
  count       = var.enable_rds || var.enable_efs ? 1 : 0
  vpc_id      = var.foundation.vpc_id
  name        = "${var.name}-data"
  description = "Isolated platform data services"
  lifecycle {
    precondition {
      condition     = var.foundation.account_id == var.account_id && var.foundation.region == var.region && var.foundation.name == var.name
      error_message = "The foundation contract identity does not match the data stack."
    }
  }
}
locals {
  ports = toset(concat(var.enable_rds ? ["5432"] : [], var.enable_efs ? ["2049"] : []))
}
resource "aws_vpc_security_group_ingress_rule" "tasks" {
  for_each                     = local.ports
  security_group_id            = aws_security_group.data[0].id
  referenced_security_group_id = var.foundation.task_sg
  ip_protocol                  = "tcp"
  from_port                    = tonumber(each.key)
  to_port                      = tonumber(each.key)
  description                  = "Traffic from private platform tasks"
}
resource "aws_vpc_security_group_egress_rule" "data" {
  for_each                     = local.ports
  security_group_id            = var.foundation.task_sg
  referenced_security_group_id = aws_security_group.data[0].id
  ip_protocol                  = "tcp"
  from_port                    = tonumber(each.key)
  to_port                      = tonumber(each.key)
  description                  = "Application traffic to owned data resources"
}
resource "aws_db_subnet_group" "data" {
  count      = var.enable_rds ? 1 : 0
  name       = var.name
  subnet_ids = var.foundation.data_subnets
}
resource "aws_iam_role" "rds_monitoring" {
  count = var.enable_rds ? 1 : 0
  name  = "${var.name}-db-monitor"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "monitoring.rds.amazonaws.com" },
    Condition = { StringEquals = { "aws:SourceAccount" = var.account_id },
    ArnLike = { "aws:SourceArn" = "arn:aws:rds:${var.region}:${var.account_id}:db:${var.name}" } }
  }] })
}
resource "aws_iam_role_policy_attachment" "rds_monitoring" {
  count      = var.enable_rds ? 1 : 0
  role       = aws_iam_role.rds_monitoring[0].name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonRDSEnhancedMonitoringRole"
}
resource "aws_db_parameter_group" "audit" {
  count  = var.enable_rds ? 1 : 0
  family = "postgres16"
  name   = "${var.name}-audit"
  parameter {
    name  = "log_statement"
    value = "ddl"
  }
  parameter {
    name  = "rds.force_ssl"
    value = "1"
  }
}

resource "aws_db_instance" "postgres" {
  count                               = var.enable_rds ? 1 : 0
  identifier                          = var.name
  engine                              = "postgres"
  parameter_group_name                = aws_db_parameter_group.audit[0].name
  monitoring_interval                 = 60
  monitoring_role_arn                 = aws_iam_role.rds_monitoring[0].arn
  iam_database_authentication_enabled = true
  depends_on                          = [aws_iam_role_policy_attachment.rds_monitoring]
  engine_version                      = "16"
  instance_class                      = var.db_class
  allocated_storage                   = 20
  max_allocated_storage               = 100
  storage_type                        = "gp3"
  storage_encrypted                   = true
  kms_key_id                          = var.kms_arn
  username                            = "platform_admin"
  manage_master_user_password         = true
  master_user_secret_kms_key_id       = var.kms_arn
  db_subnet_group_name                = aws_db_subnet_group.data[0].name
  vpc_security_group_ids              = [aws_security_group.data[0].id]
  publicly_accessible                 = false
  multi_az                            = var.multi_az
  backup_retention_period             = var.backup_days
  copy_tags_to_snapshot               = true
  deletion_protection                 = true
  skip_final_snapshot                 = false
  final_snapshot_identifier           = "${var.name}-final"
  auto_minor_version_upgrade          = true
  enabled_cloudwatch_logs_exports     = ["postgresql", "upgrade"]
  performance_insights_enabled        = true
  performance_insights_kms_key_id     = var.kms_arn
  lifecycle { prevent_destroy = true }
}
resource "aws_efs_file_system" "shared" {
  count      = var.enable_efs ? 1 : 0
  encrypted  = true
  kms_key_id = var.kms_arn
  lifecycle { prevent_destroy = true }
}
resource "aws_efs_mount_target" "shared" {
  for_each        = var.enable_efs ? { for index, subnet in var.foundation.data_subnets : tostring(index) => subnet } : {}
  file_system_id  = aws_efs_file_system.shared[0].id
  subnet_id       = each.value
  security_groups = [aws_security_group.data[0].id]
}
resource "aws_efs_access_point" "app" {
  count          = var.enable_efs ? 1 : 0
  file_system_id = aws_efs_file_system.shared[0].id
  posix_user {
    uid = 65532
    gid = 65532
  }
  root_directory {
    path = "/workload"
    creation_info {
      owner_uid   = 65532
      owner_gid   = 65532
      permissions = "0750"
    }
  }
}
resource "aws_efs_file_system_policy" "tls" {
  count          = var.enable_efs ? 1 : 0
  file_system_id = aws_efs_file_system.shared[0].id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Sid      = "DenyCleartext", Effect = "Deny", Principal = "*",
    Action   = ["elasticfilesystem:ClientMount", "elasticfilesystem:ClientWrite", "elasticfilesystem:ClientRootAccess"],
    Resource = aws_efs_file_system.shared[0].arn, Condition = { Bool = { "aws:SecureTransport" = "false" } }
  }] })
}
resource "aws_backup_plan" "data" {
  count = var.backup == null ? 0 : (var.enable_rds || var.enable_efs ? 1 : 0)
  name  = "${var.name}-daily"
  rule {
    rule_name         = "daily"
    target_vault_name = var.backup.vault_name
    schedule          = "cron(0 4 * * ? *)"
    lifecycle { delete_after = var.backup.retention_days }
  }
}
resource "aws_backup_selection" "data" {
  count        = length(aws_backup_plan.data)
  plan_id      = aws_backup_plan.data[0].id
  name         = var.name
  iam_role_arn = var.backup.role_arn
  resources    = concat(aws_db_instance.postgres[*].arn, aws_efs_file_system.shared[*].arn)
}
output "contract" {
  value = {
    account_id        = var.account_id, region = var.region, name = var.name,
    endpoint          = try(aws_db_instance.postgres[0].endpoint, null),
    master_secret_arn = try(aws_db_instance.postgres[0].master_user_secret[0].secret_arn, null),
    filesystem        = try(aws_efs_file_system.shared[0].id, null),
    filesystem_arn    = try(aws_efs_file_system.shared[0].arn, null),
    access_point      = try(aws_efs_access_point.app[0].id, null)
  }
}
