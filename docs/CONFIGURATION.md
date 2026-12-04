# Configuration and ownership

Use [the example YAML](../config/platform.example.yaml) and [versioned schema](../config/schema.json). The loader layers shared defaults, the selected profile and customer YAML. Duplicate keys, aliases, unknown fields and incompatible options fail early. Keep production values outside the repository and use ARN references for secrets.

| Key | Behavior |
| --- | --- |
| `mode`, `account_id`, `region`, `environment` | Local or future live operation and exact target identity |
| `state` | Customer state/KMS and access log destinations |
| `network` | Managed subnet CIDR and zones with NAT or endpoints, or customer VPC IDs |
| `logging` | Application KMS key, registry KMS, retention, optional Insights and SNS alarm topics |
| `data` | RDS, EFS, retention, Multi-AZ and backup plan options |
| `alb` | Routing mode, Certificate ARN, explicit CIDRs, S3 logs, WAF and Route 53 |
| `services` | Images, compute, health, environment, references, routing and scaling |

Foundation integration consumes exported VPC/subnet identifiers through `network.existing` and `network.connectivity: existing`. Use existing NAT, approved private ECR paths or other verified egress. With the DevSecOps Platform set `source: ecr` and pass the immutable ECR URI returned from that repository's approved release. No cross-repository service is required.

## Bring your own container

Choose `source: build` with `context` and `dockerfile` to build locally. Existing images use `ecr`, `external` or `prebuilt` with a complete `@sha256:` URI. External private registries require ECS-compatible Secrets Manager credentials plus a customer-approved Docker login for buyer-side pull verification. Verify private egress and ECR resource policy for cross-account registries. Configure Linux X86_64 or ARM64 and a compatible Fargate CPU/memory pair. The reference base targets X86_64.

Use a non-root numeric user with a read-only root filesystem and configure an explicit health-command vector. Set the port consistently in your container, service inputs and health check. Separate worker/internal services from routed applications. Route host names are exact. Path conditions support exact paths and prefix wildcard syntax, subject to conflict checks. Service Connect requires tested egress for its control plane. [Fargate task sizes](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definition_parameters.html)

Configuration alone never creates a resource. Optional resources require compatible settings and a reviewed, explicitly approved plan.
