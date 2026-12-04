# Architecture decisions

- Bootstrap owns state protection. Foundation owns or references networking, registry and cluster. Optional data services have independent state. Runtime owns ALB and services. Pass explicit, reviewed contracts between stacks.
- Fargate tasks live in private subnets. PrivateLink handles AWS service traffic. External registries need customer egress or managed NAT.
- Releases are immutable digest updates to the same Terraform source of truth. A rollback reviews a fresh plan for a previously healthy digest.
- Use separately addressed scaled and fixed ECS services so only scaled services delegate desired count to Application Auto Scaling. Switching modes needs an explicit state migration.
- Rolling deployment with circuit breaker is the default. Blue/Green remains outside the locally supported release.
