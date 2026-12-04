# FinOps estimate

4 December 2026 · us-east-1 · USD · 730 hours · illustrative public on-demand rates. These examples exclude discounts, taxes, credits, regional exceptions, backup growth and usage beyond the stated quantities.

| Profile example | Quantities and model | Baseline/month |
| --- | --- | ---: |
| Starter | 1 × 0.25 vCPU/0.5 GiB, 5 GB ECR, 4 interface endpoints × 2 AZs | $67.91 |
| Professional | 2 × 0.5 vCPU/1 GiB, 10 GB ECR, same endpoints, public ALB with 1 average LCU and 2 IPv4 addresses | $125.01 |
| Enterprise | 2 × Professional layouts in isolated environments with the same load | $250.01 |

Fargate basis: $0.04048 per vCPU-hour and $0.004445 per GiB-hour. One Starter task is about $9.01. Two Professional tasks are about $36.04. Storage assumes $0.10 per GB-month ECR. An ALB example uses $0.0225/hour plus $0.008/LCU-hour, around $22.27 total at one LCU. Two public IPv4 addresses add $7.30. [AWS Fargate and ALB example](https://docs.aws.amazon.com/solutions/latest/prebid-server-deployment-on-aws/cost1.html) · [ECR](https://aws.amazon.com/ecr/pricing/) · [VPC](https://aws.amazon.com/vpc/pricing/)

## Endpoints versus NAT

Four interface endpoints in two AZs × $0.01 × 730 hours ≈ $58.40 before data processing. The S3 gateway endpoint carries ECR layers. Two NAT gateways × $0.045 + two IPv4 addresses × $0.005 ≈ $73.00 fixed per month before per-GB processing, egress and inter-AZ transfer. One gateway can cost less with a different resilience trade-off. [PrivateLink](https://aws.amazon.com/privatelink/pricing/) · [NAT and public IPv4](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-instance-addressing.html)

## Additions and variable charges

- **Compute.** Use regional Fargate Spot prices for interruptible tasks and estimate autoscaling task-hours separately. [Fargate prices](https://aws.amazon.com/fargate/pricing/)
- **Persistence.** Add RDS instance-hours, storage, I/O and Multi-AZ, plus EFS storage/throughput and AWS Backup billed data. [RDS PostgreSQL](https://aws.amazon.com/rds/postgresql/pricing/) · [EFS](https://aws.amazon.com/efs/pricing/) · [AWS Backup](https://aws.amazon.com/backup/pricing/)
- **Operations.** Add CloudWatch ingested and retained GB, Container Insights, alarms, Secrets Manager monthly secret counts and API calls, KMS keys and requests, WAF rules and requests, Route 53 zones/queries, S3 requests/versions and data transfer. [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/) · [Secrets Manager](https://aws.amazon.com/secrets-manager/pricing/) · [KMS](https://aws.amazon.com/kms/pricing/) · [WAF](https://aws.amazon.com/waf/pricing/) · [Route 53](https://aws.amazon.com/route53/pricing/) · [S3](https://aws.amazon.com/s3/pricing/)
- **GitHub.** 100 paid Linux runner minutes × $0.006 = $0.60; add storage and plan-specific allowances. [GitHub Actions pricing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
