mock_provider "aws" {
  override_during = plan
}
variables {
  name        = "platform-test"
  region      = "us-east-1"
  account_id  = "111122223333"
  foundation  = { "name" : "platform-test", "region" : "us-east-1", "account_id" : "111122223333", "vpc_id" : "vpc-00112233", "app_subnets" : ["subnet-00112233", "subnet-00112234"], "data_subnets" : ["subnet-00112235", "subnet-00112236"], "edge_subnets" : ["subnet-00112237", "subnet-00112238"], "task_sg" : "sg-00112233", "cluster" : "platform-test", "log_group" : "/ecs/platform-test", "log_group_arn" : "arn:aws:logs:us-east-1:111122223333:log-group:/ecs/platform-test", "registries" : {}, "spot" : false }
  kms_arn     = "arn:aws:kms:us-east-1:111122223333:key/00000000-0000-0000-0000-000000000000"
  enable_rds  = false
  enable_efs  = false
  multi_az    = false
  db_class    = "db.t4g.micro"
  backup_days = 7
}
run "data_disabled" {
  command = plan
  assert {
    condition     = length(aws_db_instance.postgres) == 0 && length(aws_efs_file_system.shared) == 0
    error_message = "Data resources are opt-in."
  }
}
run "private_storage" {
  command = plan
  variables {
    enable_rds = true
    enable_efs = true
  }
  assert {
    condition     = !aws_db_instance.postgres[0].publicly_accessible && aws_efs_file_system.shared[0].encrypted
    error_message = "Data resources must be private and encrypted."
  }
}
