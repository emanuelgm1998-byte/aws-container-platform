# Operations and recovery

Inspect `status --confirm-account ACCOUNT` in an authorized session. `report` reads local evidence. Configure SNS action ARNs to enable CPU, memory and healthy target alarms. Logs are stored under the foundation log group with selected retention. Container Insights is opt-in and billed by usage.

Scale fixed services by updating their configured desired count using a reviewed runtime plan. The `scale` command prepares a plan for an explicit count change. Set desired count in YAML first, then pass that value to the command. For a prebuilt-image rollback, update the YAML to the verified previous digest before planning. Autoscaled services use configured bounds and target tracking; Terraform does not reset their desired count. A fixed/scaled migration has a different resource address and needs independent review.

A failed first deployment has no prior good ECS revision. After subsequent failures, the circuit breaker can restore a previous completed ECS deployment. The CLI also offers `rollback --service NAME --confirm-account ACCOUNT` to prepare a new plan for the previously healthy digest. Review and apply that plan. Database snapshots, EFS restores and infrastructure/state recovery are separate operations. Database migration reversal requires an application-specific procedure.

Blue/Green and persistent hosted-workflow application history are outside the supported local candidate. Gain production acceptance by testing isolated credentials, trust, ECR, circuit breaker, log delivery, image pull, reachability, and backups/restores in the buyer's authorized account.
