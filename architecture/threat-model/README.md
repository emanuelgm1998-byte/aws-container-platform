# Threat model

| Boundary | Threat | Control and residual risk |
| --- | --- | --- |
| Pull request → runner | Untrusted contribution accesses AWS | CI has read-only permission; cloud workflows use manual dispatch and trusted branch conditions. |
| GitHub → AWS | OIDC identity substitution | Exact subjects, audience and buyer permission boundaries. Apply requires an independently reviewed environment. |
| Plan → apply | Plan tampering | Exact SHA-256, source, environment and config verification. GitHub plan artifacts are encrypted and expire. |
| Registry → task | Mutable or incompatible image | Digest pinning, architecture inspection and vulnerability gate. Trusted registries and risk remediation remain buyer obligations. |
| Tasks → network | Excess reachability | Private ENIs, scoped ingress and endpoint rules. Buyer owns egress safeguards for external networks. |
| Data and state | Accidental destruction or disclosure | KMS, versioning, separate ownership and optional backups. Restore, rotation and backup acceptance require an authorized AWS run. |
