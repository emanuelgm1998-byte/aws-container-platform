variable "name" { type = string }
variable "cidr" { type = string }
variable "azs" { type = list(string) }
variable "connectivity" { type = string }
variable "enable_public" { type = bool }
variable "flow_logs_bucket_arn" {
  type    = string
  default = ""
}
locals {
  zones  = { for i, az in var.azs : az => i }
  public = var.enable_public || var.connectivity == "nat" ? local.zones : {}
}
resource "aws_vpc" "this" {
  cidr_block           = var.cidr
  enable_dns_support   = true
  enable_dns_hostnames = true
}
resource "aws_default_security_group" "deny" {
  vpc_id = aws_vpc.this.id
}
resource "aws_flow_log" "network" {
  count                = var.flow_logs_bucket_arn == "" ? 0 : 1
  vpc_id               = aws_vpc.this.id
  traffic_type         = "ALL"
  log_destination_type = "s3"
  log_destination      = "${var.flow_logs_bucket_arn}/${var.name}/"
}
resource "aws_subnet" "app" {
  for_each                = local.zones
  vpc_id                  = aws_vpc.this.id
  availability_zone       = each.key
  cidr_block              = cidrsubnet(var.cidr, 4, each.value)
  map_public_ip_on_launch = false
  tags                    = { Tier = "application" }
}
resource "aws_subnet" "data" {
  for_each          = local.zones
  vpc_id            = aws_vpc.this.id
  availability_zone = each.key
  cidr_block        = cidrsubnet(var.cidr, 4, each.value + 5)
  tags              = { Tier = "data" }
}
resource "aws_subnet" "edge" {
  for_each                = local.public
  vpc_id                  = aws_vpc.this.id
  availability_zone       = each.key
  cidr_block              = cidrsubnet(var.cidr, 4, each.value + 10)
  map_public_ip_on_launch = false
  tags                    = { Tier = "edge" }
}
resource "aws_internet_gateway" "edge" {
  count  = length(local.public) == 0 ? 0 : 1
  vpc_id = aws_vpc.this.id
}
resource "aws_route_table" "edge" {
  count  = length(local.public) == 0 ? 0 : 1
  vpc_id = aws_vpc.this.id
}
resource "aws_route" "internet" {
  count                  = length(local.public) == 0 ? 0 : 1
  route_table_id         = aws_route_table.edge[0].id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.edge[0].id
}
resource "aws_route_table_association" "edge" {
  for_each       = aws_subnet.edge
  subnet_id      = each.value.id
  route_table_id = aws_route_table.edge[0].id
}
resource "aws_eip" "nat" {
  for_each = var.connectivity == "nat" ? local.zones : {}
  domain   = "vpc"
}
resource "aws_nat_gateway" "this" {
  for_each      = aws_eip.nat
  subnet_id     = aws_subnet.edge[each.key].id
  allocation_id = each.value.id
  depends_on    = [aws_internet_gateway.edge]
}
resource "aws_route_table" "app" {
  for_each = local.zones
  vpc_id   = aws_vpc.this.id
}
resource "aws_route" "nat" {
  for_each               = aws_nat_gateway.this
  route_table_id         = aws_route_table.app[each.key].id
  destination_cidr_block = "0.0.0.0/0"
  nat_gateway_id         = each.value.id
}
resource "aws_route_table_association" "app" {
  for_each       = aws_subnet.app
  subnet_id      = each.value.id
  route_table_id = aws_route_table.app[each.key].id
}
resource "aws_route_table" "data" {
  for_each = local.zones
  vpc_id   = aws_vpc.this.id
}
resource "aws_route_table_association" "data" {
  for_each       = aws_subnet.data
  subnet_id      = each.value.id
  route_table_id = aws_route_table.data[each.key].id
}
output "vpc_id" { value = aws_vpc.this.id }
output "app" { value = values(aws_subnet.app)[*].id }
output "data" { value = values(aws_subnet.data)[*].id }
output "edge" { value = values(aws_subnet.edge)[*].id }
output "app_routes" { value = values(aws_route_table.app)[*].id }
