"""Central configuration validation and explicit stack contracts."""
import fnmatch
import ipaddress
import json
import re

import yaml
from jsonschema import Draft202012Validator

from .common import ROOT, Problem


class UniqueLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise Problem("YAML aliases are unsupported.")
        return super().compose_node(parent, index)


def mapping(loader, node):
    output = {}
    for key, value in node.value:
        name = loader.construct_object(key)
        if not isinstance(name, str) or name in output:
            raise Problem("YAML keys must be unique strings.")
        output[name] = loader.construct_object(value)
    return output


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)


def read(path):
    source = path.read_bytes()
    need(len(source) <= 262144, "Configuration exceeds 256 KiB.")
    value = yaml.load(source.decode(), Loader=UniqueLoader)
    need(isinstance(value, dict), "Expected a YAML object.")
    return value


def merge(base, extra):
    value = dict(base)
    for key, item in extra.items():
        before = value.get(key)
        value[key] = merge(before, item) if isinstance(before, dict) and isinstance(item, dict) else item
    return value


def need(ok, reason):
    if not ok:
        raise Problem(reason)


DIGEST = re.compile(r"[a-z0-9][a-z0-9._:/-]+@sha256:[0-9a-f]{64}")
FARGATE = {256:{512,1024,2048},512:set(range(1024,4097,1024)),1024:set(range(2048,8193,1024)),
           2048:set(range(4096,16385,1024)),4096:set(range(8192,30721,1024)),
           8192:set(range(16384,61441,4096)),16384:set(range(32768,122881,8192))}
DEFAULT = {"source": "build", "image": "", "context": "examples/sample-api", "dockerfile": "Dockerfile", "port": 8080,
               "cpu": 256, "memory": 512, "architecture": "X86_64", "desired": 1, "critical": False, "spot": False, "discover": False,
               "mount_path": "", "user": "65532:65532", "readonly": True, "health_command": ["CMD", "/usr/bin/python", "/app/health.py"],
               "health_path": "/health", "environment": {}, "secrets": {}, "secret_kms_arns": [], "registry_secret": "", "route": None, "scaling": None}


def load(path):
    raw = read(path)
    profile = raw.get("profile", "starter")
    need(profile in ("starter", "professional", "enterprise"), "Invalid profile.")
    cfg = merge(merge(read(ROOT/"config/platform.example.yaml"),read(ROOT/f"profiles/{profile}.yaml")), raw)
    schema = json.loads((ROOT/"config/schema.json").read_bytes())
    error = next(Draft202012Validator(schema).iter_errors(cfg), None)
    if error:
        raise Problem(f"Schema {error.validator} constraint: {'.'.join(map(str,error.absolute_path)) or 'root'}")
    cfg["services"] = [merge(DEFAULT,item) for item in cfg["services"]]
    check(cfg)
    return cfg


def overlap(first, second):
    return any(fnmatch.fnmatchcase(a,b) or fnmatch.fnmatchcase(b,a) for a in first or ["*"] for b in second or ["*"])


def check(cfg):
    network, alb, data, features = [cfg[k] for k in ("network","alb","data","features")]
    region, account, services = cfg["region"], cfg["account_id"], cfg["services"]
    need(re.fullmatch(r"[a-z][a-z0-9-]{2,25}",cfg["name"]), "Invalid platform name.")
    need(re.fullmatch(r"[a-z][a-z0-9-]{1,23}",cfg["environment"]), "Invalid environment name.")
    need(re.fullmatch(r"[a-z]{2}-[a-z0-9-]+-[0-9]+", region) and not region.startswith(("cn-","us-gov-")), "Unsupported AWS region syntax or partition.")
    need(not account or re.fullmatch(r"[0-9]{12}",account), "Invalid AWS account identifier.")
    need(cfg["logging"]["retention"] in {30,60,90,120,150,180,365,400,545,731,1096,1827,2192,2557,2922,3288,3653}, "Invalid CloudWatch retention.")
    existing = network["existing"]
    need(bool(existing) == (network["connectivity"] == "existing"), "Existing mode requires an explicit VPC contract.")
    need(cfg["integration"] not in ("existing","foundation") or existing is not None, "Existing VPC required.")
    if existing:
        subnets = existing["app"] + existing["data"] + existing["edge"]
        need(re.fullmatch(r"vpc-[0-9a-f]+",existing["vpc_id"]) and all(re.fullmatch(r"subnet-[0-9a-f]+",s) for s in subnets)
             and len(existing["app"]) >= 2 and len(set(subnets)) == len(subnets), "Invalid or overlapping external subnet IDs.")
        need(existing["egress_confirmed"], "Confirm external subnet connectivity.")
        need(not (data["enable_rds"] or data["enable_efs"]) or len(existing["data"]) >= 2, "Data needs at least two subnets.")
    else:
        cidr = ipaddress.IPv4Network(network["cidr"])
        need(cidr.is_private and 16 <= cidr.prefixlen <= 23, "Use a private VPC CIDR /16 to /23.")
        azs = network["azs"]
        need(2 <= len(set(azs)) == len(azs) <= 3 and all(re.fullmatch(region+"[a-z]",az) for az in azs), "Provide two or three distinct regional AZs.")
    if cfg["mode"] == "deployment":
        need(account and all(cfg["state"].values()) and cfg["logging"]["kms_arn"], "Deployment needs account, state, audit and KMS configuration.")
        need(cfg["state"]["bucket"] != cfg["state"]["audit_bucket"], "Use separate state and audit buckets.")
        for key in (cfg["state"]["kms_arn"],cfg["logging"]["kms_arn"],cfg["logging"]["registry_kms_arn"],data["kms_arn"]):
            need(not key or key.startswith(f"arn:aws:kms:{region}:{account}:key/"), "A configured KMS key must belong to the target.")
    need(not (data["enable_efs"] or data["enable_rds"]) or data["kms_arn"].startswith(f"arn:aws:kms:{region}:"), "Data services require regional KMS.")
    need(7 <= data["backup_days"] <= 35 and (not data["multi_az"] or data["enable_rds"]), "Invalid RDS settings.")
    need(not data["backup"] or data["enable_rds"] or data["enable_efs"], "Backup requires selected data resources.")
    need(not features["service_connect"] or network["connectivity"] != "endpoints", "Service Connect requires managed NAT or verified external connectivity.")
    names = set()
    routes = []
    for service in services:
        service_constraints(cfg, service)
        name, route = service["name"], service["route"]
        need(name not in names, "Service names must be unique.")
        names.add(name)
        if route:
            need(1 <= route["priority"] <= 50000 and (route["hosts"] or route["paths"]), "Invalid route conditions or priority.")
            need(all(re.fullmatch(r"[a-z0-9][a-z0-9.-]+",x) for x in route["hosts"]) and
                 all(re.fullmatch(r"/[A-Za-z0-9/_.*-]*",x) and ("*" not in x or x.endswith("/*") and x.count("*")==1) for x in route["paths"])
                 and len(route["hosts"])+len(route["paths"]) <= 5 and max(len(route["hosts"]),len(route["paths"])) <= 3, "Invalid ALB route patterns.")
            for previous in routes:
                need(previous["priority"] != route["priority"] and not
                     (overlap(previous["hosts"],route["hosts"]) and overlap(previous["paths"],route["paths"])), "Conflicting listener rules.")
            routes.append(route)
    need(len(services) == 1 or cfg["profile"] != "starter", "Starter supports a single service.")
    need(bool(routes) == (alb["mode"] != "off"), "ALB configuration and service routes must agree.")
    if routes:
        need(alb["logging_bucket"] and alb["cidrs"], "ALB needs an approved logging bucket and explicit CIDRs.")
        need(alb["mode"] not in ("public","demo") or (len(existing["edge"])>=2 if existing else network["enable_public"]), "Public ALB needs edge subnets.")
        need(alb["mode"] != "public" or alb["certificate_arn"].startswith(f"arn:aws:acm:{region}:"), "Public production ALB needs ACM TLS.")
        for value in alb["cidrs"]:
            need(ipaddress.IPv4Network(value).prefixlen > 0 or alb["mode"] != "demo", "HTTP demo requires scoped CIDRs.")
        need(bool(alb["zone_id"]) == bool(alb["dns_name"]), "Route 53 requires both name and zone.")
        need(not alb["redirect_http"] or alb["certificate_arn"], "Redirect requires HTTPS.")
    github = cfg["github"]
    if github:
        need(re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+",github["repository"]) and
             re.fullmatch(r"[A-Za-z0-9_./-]+",github["branch"]) and re.fullmatch(r"[A-Za-z0-9-]+",github["environment"]), "Invalid OIDC trust subject.")
        for k in ("boundary_arn","plan_policy_arn","deploy_policy_arn"):
            need(account and github[k].startswith(f"arn:aws:iam::{account}:policy/"), "OIDC roles need approved customer IAM policies.")


def service_constraints(cfg, s):
    need(re.fullmatch(r"[a-z][a-z0-9-]{1,23}",s["name"]), "Invalid service identifier.")
    need(s["memory"] in FARGATE.get(s["cpu"],()), f"Invalid Fargate CPU/memory for {s['name']}.")
    need(1<=s["port"]<=65535 and 1<=s["desired"]<=100, "Invalid port or task count.")
    need(len(s["health_command"])>=2 and s["health_command"][0]=="CMD" and s["health_path"].startswith("/"), "Use an explicit health-check CMD.")
    need(re.fullmatch(r"[1-9][0-9]*(?::[0-9]+)?",s["user"]), "Configure a numeric non-root container user.")
    need(not s["critical"] or s["desired"]>=2, "Critical services require two or more tasks.")
    need(not s["spot"] or cfg["features"]["spot"] and not s["critical"], "Spot requires explicit opt-in and noncritical service.")
    need(not s["discover"] or cfg["features"]["service_connect"], "Discovery requires Service Connect.")
    need(not s["mount_path"] or cfg["data"]["enable_efs"] and s["mount_path"].startswith("/"), "Persistent mount requires EFS.")
    if s["scaling"]:
        limit=s["scaling"]
        need(1<=limit["minimum"]<=s["desired"]<=limit["maximum"]<=200 and 10<=limit["cpu_target"]<=90 and
             (not s["critical"] or limit["minimum"]>=2), "Invalid autoscaling limits.")
    if s["source"] != "build" or s["image"]:
        need(DIGEST.fullmatch(s["image"]), "Every existing image must have an immutable digest.")
        ecr = re.match(r"([0-9]{12})\.dkr\.ecr\.([a-z0-9-]+)\.amazonaws\.com/",s["image"])
        need(s["source"]!="ecr" or ecr, "Use an ECR image URI.")
        need(cfg["network"]["connectivity"]!="endpoints" or
             (ecr and ecr[2]==cfg["region"] and (not cfg["account_id"] or ecr[1]==cfg["account_id"])), "Image needs same-account, same-region ECR in endpoint mode.")
    refs = list(s["secrets"].values()) + ([s["registry_secret"]] if s["registry_secret"] else [])
    need(all(re.fullmatch(r"arn:aws:secretsmanager:[a-z0-9-]+:[0-9]{12}:secret:[A-Za-z0-9/_+=.@-]+(?::[\w-]*:[\w-]*:[\w-]*)?",ref) for ref in refs), "Supply valid Secrets Manager references.")
    need(cfg["network"]["connectivity"] != "endpoints" or all(ref.startswith("arn:aws:secretsmanager:"+cfg["region"]+":") for ref in refs), "Endpoint mode needs regional secrets.")
    need(not set(s["environment"]) & set(s["secrets"]), "Environment and secret keys must be distinct.")
    for name in s["environment"]:
        need(not re.search(r"PASSWORD|SECRET|TOKEN|PRIVATE_KEY|API_KEY",name,re.IGNORECASE), "Use secret references for sensitive values.")


def inputs(cfg, stack, foundation=None, data_contract=None, digests=None):
    root = {k:cfg[k] or "111122223333" for k in ("account_id","name","region")}
    if stack=="bootstrap":
        return dict(root,state_bucket=cfg["state"]["bucket"],audit_bucket=cfg["state"]["audit_bucket"],state_kms_arn=cfg["state"]["kms_arn"])
    if stack=="foundation":
        network = dict(cfg["network"])
        if network["existing"]:
            network["existing"]={k:v for k,v in network["existing"].items() if k!="egress_confirmed"}
        registry={s["name"]:s["image"].split("@")[0] for s in cfg["services"] if s["source"] in ("build","ecr")}
        return dict(root,network=network,registries=registry,log_kms_arn=cfg["logging"]["kms_arn"],
                    registry_kms_arn=cfg["logging"]["registry_kms_arn"],log_retention=cfg["logging"]["retention"],
                    container_insights=cfg["logging"]["insights"],enable_spot=cfg["features"]["spot"],
                    enable_service_connect=cfg["features"]["service_connect"],github=cfg["github"])
    if stack=="data":
        return dict(root,foundation=foundation,**cfg["data"])
    actual={}
    for s in cfg["services"]:
        image=(digests or {}).get(s["name"],s["image"])
        need(DIGEST.fullmatch(image),f"Resolve a published image digest for {s['name']} first.")
        actual[s["name"]]={k:v for k,v in s.items() if k not in {"name","source","context","dockerfile","critical"}}
        actual[s["name"]]["image"]=image
    return dict(root,foundation=foundation,data_contract=data_contract,services=actual,alb=cfg["alb"],
                alarm_topics=cfg["logging"]["alarm_topics"])
