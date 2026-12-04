# Final engineering report

AWS Container Platform · Architecture V3 · Project 03/07 · 4 December 2026

## Executive summary

The project provides modular ECS Fargate infrastructure, an inspectable central configuration, a buyer-operated approval workflow and deterministic distribution. Development Mode remained active during local validation. No AWS account or credentials were used. GitHub workflows and repository publication were not executed.

The archive is a local distribution for review. The strict security gate has six unresolved findings. The project therefore does not carry a production or ready-to-deploy acceptance label.

## Implemented architecture

- Bootstrap manages the private S3 state bucket, KMS encryption, versioning and audit delivery. The downstream stack backends use S3 lockfiles.
- Foundation manages or references the network, ECR, cluster and OIDC. Managed connectivity is NAT or service endpoints. External subnets and connectivity are contracts.
- Data optionally creates encrypted RDS PostgreSQL and EFS, with recovery controls and optional AWS Backup.
- Runtime owns independent private ECS services, health checks, optional ALB IP targets, ACM, Route 53 alias, WAF attachment, alarms, autoscaling and Service Connect.
- The CLI implements installation, configuration, preflight, validation, build, scan, publish, plan, deploy, status, scale, rollback, report, packaging and version. Cloud execution requires the buyer's confirmed assumed-role session and approval of the saved plan.

Starter is single-service. Professional and Enterprise support multiple services with the same modules and longer retention defaults. Standalone, customer networking, Foundation output mapping and DevSecOps digest integration are supported without dependencies on the developer's account.

## Observed validation

Eleven Python tests and six Terraform AWS mock plans passed. Terraform formatting, backend-disabled initialization and provider-schema validation passed. Ruff, TFLint, Gitleaks, actionlint, YAML/schema and local documentation links passed. Trivy passed the Dockerfile and the reference filesystem archive at high/critical thresholds. Syft generated an SPDX source inventory with 26 components. Checkov reported 164 passed, six failed and zero skipped. [Rule-level evidence](VALIDATION.md)

Docker Engine was unavailable. The image test used a local archive composed from the pinned verified base layers and the two reference Python files. It does not test a Docker build or an ECS task. Linux-native installation, actual OIDC federation, hosted actions, AWS image pull, deployment, autoscaling and data recovery remain untested. Blue/Green deployment and Cosign signing are not available in this version.

## Three engineering reviews

1. Architecture and reliability. Separated stack outputs and inputs, narrowed the default connectivity, corrected the Terraform heterogeneous IAM conditional and validated fixed, scaled and private runtimes.
2. Security and reproducibility. Confirmed subprocess blocking in Development Mode and added explicit RDS TLS, IAM authentication, logs and enhanced monitoring. The packaging allowlist excludes customer configuration, state, plans and tool caches. Retained strict Checkov gates and recorded the six findings.
3. Commercial installation. Compared prior project presentation, rendered the original 03/07 banner layout with its shared griffin and TM, used the exact certification artwork, validated the README links, and packaged an English and Spanish buyer journey. The separate `dist/verification.json` records the final ZIP digest and results from its clean Windows extraction.

## Score

Engineering self-assessment based on delivered code and observed checks. It is not a certification.

| Category | Score | Basis |
| --- | ---: | --- |
| AWS Solutions Architecture | 13/15 | Four contracts and private multi-AZ design; real AZ and endpoint acceptance pending. |
| Container Engineering | 13/15 | BYOC, digest and architecture gates, HTTP tests and archived scan; engine/ECS acceptance pending. |
| Terraform Engineering | 13/15 | Four validated roots, version locks and six mocks; provider-backed changes untested. |
| Cloud Security | 10/15 | Credential gates, constrained ingress and RDS hardening; six Checkov findings remain. |
| Reliability and Scalability | 8/10 | Circuit breaker and separate desired-count ownership; failover and rollback untested in AWS. |
| DevSecOps Automation | 7/10 | Static workflow validation and local scanners; hosted runs and image signing pending. |
| Reproducibility and Installation | 8/10 | Portable pins and deterministic ZIP; scanner transitive lock and native Linux proof pending. |
| Commercial Presentation | 9/10 | Complete bilingual presentation and evidence; license approval pending. |
| **Total** | **81/100** | |

[Cost model](COST-ESTIMATION.md) · [Compatibility](COMPATIBILITY.md) · [Future deployment](docs/DEPLOYMENT.md)
