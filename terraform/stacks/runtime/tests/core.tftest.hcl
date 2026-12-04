mock_provider "aws" {
  override_during = plan
}
variables {
  name         = "platform-test"
  region       = "us-east-1"
  account_id   = "111122223333"
  foundation   = { "name" : "platform-test", "region" : "us-east-1", "account_id" : "111122223333", "vpc_id" : "vpc-00112233", "app_subnets" : ["subnet-00112233", "subnet-00112234"], "data_subnets" : ["subnet-00112235", "subnet-00112236"], "edge_subnets" : ["subnet-00112237", "subnet-00112238"], "task_sg" : "sg-00112233", "cluster" : "platform-test", "log_group" : "/ecs/platform-test", "log_group_arn" : "arn:aws:logs:us-east-1:111122223333:log-group:/ecs/platform-test", "registries" : {}, "spot" : false }
  alb          = { "mode" : "off", "certificate_arn" : "", "cidrs" : [], "logging_bucket" : "", "waf_arn" : "", "zone_id" : "", "dns_name" : "", "redirect_http" : false }
  services     = { "api" : { "image" : "111122223333.dkr.ecr.us-east-1.amazonaws.com/platform-test/api@sha256:0000000000000000000000000000000000000000000000000000000000000000", "port" : 8080, "cpu" : 256, "memory" : 512, "architecture" : "X86_64", "desired" : 1, "health_command" : ["CMD", "/usr/bin/python", "/app/health.py"], "health_path" : "/health", "environment" : {}, "secrets" : {}, "secret_kms_arns" : [], "registry_secret" : "", "user" : "65532:65532", "readonly" : true, "spot" : false, "discover" : false, "mount_path" : "" } }
  alarm_topics = []
}
run "private_service_without_alb" {
  command = plan
  assert {
    condition     = length(module.service) == 1 && length(aws_lb.this) == 0
    error_message = "Unrouted services must not create ALBs."
  }
}
run "multiple_services_and_https" {
  command = plan
  variables {
    alb      = { "mode" : "public", "certificate_arn" : "arn:aws:acm:us-east-1:111122223333:certificate/00000000-0000-0000-0000-000000000000", "cidrs" : ["192.0.2.0/24"], "logging_bucket" : "test-access-logs", "waf_arn" : "", "zone_id" : "", "dns_name" : "", "redirect_http" : false }
    services = { "api" : { "image" : "111122223333.dkr.ecr.us-east-1.amazonaws.com/platform-test/api@sha256:0000000000000000000000000000000000000000000000000000000000000000", "port" : 8080, "cpu" : 256, "memory" : 512, "architecture" : "X86_64", "desired" : 1, "health_command" : ["CMD", "/usr/bin/python", "/app/health.py"], "health_path" : "/health", "environment" : {}, "secrets" : {}, "secret_kms_arns" : [], "registry_secret" : "", "user" : "65532:65532", "readonly" : true, "spot" : false, "discover" : false, "mount_path" : "", "route" : { "priority" : 10, "hosts" : [], "paths" : ["/api/*"] }, "scaling" : { "minimum" : 1, "maximum" : 4, "cpu_target" : 60 } }, "worker" : { "image" : "111122223333.dkr.ecr.us-east-1.amazonaws.com/platform-test/api@sha256:0000000000000000000000000000000000000000000000000000000000000000", "port" : 8080, "cpu" : 256, "memory" : 512, "architecture" : "X86_64", "desired" : 1, "health_command" : ["CMD", "/usr/bin/python", "/app/health.py"], "health_path" : "/health", "environment" : {}, "secrets" : {}, "secret_kms_arns" : [], "registry_secret" : "", "user" : "65532:65532", "readonly" : true, "spot" : false, "discover" : false, "mount_path" : "" } }
  }
  assert {
    condition     = length(module.service) == 2 && aws_lb_listener.application[0].protocol == "HTTPS"
    error_message = "Optional HTTPS routing must leave workers independent."
  }
}
