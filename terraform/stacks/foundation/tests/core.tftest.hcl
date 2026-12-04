mock_provider "aws" {
  override_during = plan
}
variables {
  name                   = "platform-test"
  region                 = "us-east-1"
  account_id             = "111122223333"
  network                = { "cidr" : "10.42.0.0/16", "azs" : ["us-east-1a", "us-east-1b"], "connectivity" : "endpoints", "enable_public" : false, "flow_logs_bucket_arn" : "" }
  registries             = { "api" : "" }
  log_kms_arn            = "arn:aws:kms:us-east-1:111122223333:key/00000000-0000-0000-0000-000000000000"
  log_retention          = 30
  container_insights     = false
  enable_service_connect = false
  enable_spot            = false
}
run "endpoints_only" {
  command = plan
  assert {
    condition     = length(aws_vpc_endpoint.private) == 4 && length(aws_vpc_endpoint.s3) == 1 && length(aws_ecr_repository.app) == 1
    error_message = "Endpoint deployment and registry must be selected correctly."
  }
}
