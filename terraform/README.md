# Terraform roots and modules

| Root | Owns | Input from prior root |
| --- | --- | --- |
| [Bootstrap](bootstrap/) | Private versioned S3 state and logging with KMS | Customer account, KMS key and distinct audit bucket |
| [Foundation](stacks/foundation/) | ECS, ECR, task security group, logs, optional OIDC and network | Approved S3 backend for state |
| [Data](stacks/data/) | Optional RDS, EFS, backups and transport security rules | Foundation outputs |
| [Runtime](stacks/runtime/) | Task definitions, ECS services, target groups, ALB and monitoring | Foundation and optional Data outputs |

[Network module](modules/network/) manages tiered subnet routing. [Service module](modules/service/) owns per-service task roles, ECS revisions and optional autoscaling. Remote state keys are environment and stack scoped. Bootstrap begins with dedicated local state; manage that state using the buyer's protected administrative process. State locking uses Terraform S3 lockfiles for the remote stacks. [Provider documentation](https://developer.hashicorp.com/terraform/language/backend/s3)
