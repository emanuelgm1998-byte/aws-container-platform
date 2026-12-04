# Future authorized deployment

Obtain approval from the account owner. Prepare customer KMS keys and S3 access-log destinations. Grant CloudWatch Logs access to its CMK in the Region. ALB access logs require a supported destination bucket policy. If the audit bucket uses restrictions, grant the relevant service delivery principal. Install AWS CLI v2 and Docker on the operator host.

## Local buyer path

1. Set mode to `deployment` and configure the AWS account, Region, environment and resource ownership. Export temporary assumed-role credentials from your approved broker. Profile and permanent credentials are intentionally outside this CLI.
2. Run `python -m container_platform plan --stack bootstrap --confirm-account ACCOUNT`. Review the local binary plan privately and the sanitized JSON. Run `deploy --stack bootstrap --confirm-account ACCOUNT --approve-plan HASH` after authorization. Bootstrap local state lives in the deployment workspace. Restrict directory ACLs and retain an approved encrypted backup. The other three stacks use the S3 remote backend and lockfile. Migrate bootstrap state only through a deliberate separate administrative procedure.
3. Repeat plan and deploy for `foundation`, then for `data` if RDS/EFS are selected. Review the resulting Terraform output contracts. Initial federation must be created by an authorized operator. Supply customer-managed IAM policies for state access, scoped read-only planning and narrowly scoped writes. Existing GitHub OIDC providers can be referenced.
4. For an owned ECR build source run `publish --service NAME --confirm-account ACCOUNT`. It builds and scans, pushes an immutable tag, confirms the registry manifest and checkpoints the digest. Existing image users set a digest-pinned image directly. Runtime planning pulls that exact digest, checks the OS and architecture and scans it before generating a plan.
5. Create and inspect the Runtime plan, then apply the exact approved hash. Success requires ECS stable services with the expected digest. Save the workspace and its verified release history securely between runs. Use `report` for the checkpoint summary.

The CLI binds changes to the specific file, account, region, source and configuration and rejects plans with deletions and replacements. Scope the plan and deployment identities separately during account acceptance. Apply is never invoked by entering Deployment Mode alone.

## GitHub buyer path

The manual delivery workflow defaults to disabled. It applies remote stacks only after bootstrap and initial OIDC setup. Set repo variables for account, region, plan/deploy role ARNs, GitHub environment and deployment YAML. Set a high-entropy `CONTAINER_PLAN_KEY` secret. Require independent reviewers, restrict the protected environment to the trusted branch and disallow self approval and bypass where available. After reviewing the trust policy and IAM capabilities, enable `CONTAINER_ENABLE_AWS=true`. The plan summary appears before apply. Release digests should already be present in reviewed YAML. The one-day plan artifact is AES256-encrypted. Use an approved durable checkpoint store for cross-run rollback history. [GitHub protection rules](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments)
