# Security

Development Mode blocks plan, deploy, publish, scale, rollback and AWS status before calling services. Local Terraform validation scrubs inherited AWS and Terraform variables, disables AWS metadata and initializes without a remote backend. Mock suites avoid provider API calls.

Future operation uses short-lived roles. Keep deployment environments protected, state access scoped to the environment prefix and ECR permissions scoped by registry. Buyer-owned CloudWatch and state KMS key policies must authorize the appropriate service and operators. Use Secrets Manager ARN references rather than values. Treat binary plans, state and temporary credentials as sensitive.

Gitleaks, Checkov, Trivy, TFLint and software inventory checks are independent. Consult the [validation report](VALIDATION.md) and [threat model](architecture/threat-model/README.md) for actual evidence. Report vulnerabilities through the owner’s preferred private channel.
