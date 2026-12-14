"""Buyer-only operations. No cloud process starts before the mode gate."""
import json
import re
import shutil
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path

from .common import ROOT, STACKS, WORK, isolated, run, save, stable, tool
from .configuration import DIGEST, inputs, need


def gate(cfg, confirmation):
    need(cfg["mode"] == "deployment", "AWS operations are blocked in Development Mode.")
    need(confirmation == cfg["account_id"], "Confirm the exact AWS account.")
    need(str(confirmation).isdigit(), "An AWS account is required.")


def selection(cfg, name):
    matches = [s for s in cfg["services"] if s["name"] == name]
    need(len(matches)==1, "Choose a configured service with --service.")
    return matches[0]


def local_image(cfg, service):
    return f"{cfg['name']}-{service['name']}:candidate"


def platform(service):
    return "linux/arm64" if service["architecture"] == "ARM64" else "linux/amd64"


def build(cfg, name):
    s = selection(cfg,name)
    need(s["source"]=="build", "This service uses an existing image.")
    context = Path(s["context"]).resolve()
    file = (context / s["dockerfile"]).resolve()
    need(context.is_dir() and file.is_relative_to(context) and file.is_file(), "Provide a Dockerfile inside its context.")
    with_env = isolated(WORK/"local-env")
    with_env["DOCKER_BUILDKIT"] = "1"
    image = local_image(cfg,s)
    run(["docker","build","--platform",platform(s),"-f",str(file),"-t",image,str(context)],
        cwd=Path.cwd(), env=with_env, timeout=1800, capture=False)
    return image


def image_gate(image, *, archive=False, quiet=False):
    need(bool(image) and not str(image).startswith("-"), "Provide a valid image or archive.")
    fmt = ["--input",str(Path(image).resolve())] if archive else ["--image-src","docker",str(image)]
    env = isolated(WORK/"local-env")
    env["TRIVY_CACHE_DIR"] = str(WORK/"cache/trivy")
    run(["trivy","image","--scanners","vuln,secret","--severity","HIGH,CRITICAL","--exit-code","1",
         "--no-progress",*fmt], env=env, timeout=1200, capture=quiet)


def digest(data):
    return sha256(data).hexdigest()


class Deployment:
    def __init__(self,cfg,confirmation):
        gate(cfg,confirmation)
        self.cfg = cfg
        self.directory = WORK/"deployment"/cfg["account_id"]/cfg["region"]/cfg["environment"]/cfg["name"]
        self.directory.mkdir(parents=True,exist_ok=True)
        self.env = isolated(self.directory/"environment",cloud=True)
        self.env["AWS_REGION"] = self.env["AWS_DEFAULT_REGION"] = cfg["region"]
        identity = self.aws("sts","get-caller-identity")
        need(identity["Account"]==cfg["account_id"] and ":assumed-role/" in identity["Arn"],
             "Expected an assumed role in the configured AWS account.")
        self.state = self.directory/"checkpoint.json"
        self.docker_config = tempfile.TemporaryDirectory(prefix="container-registry-")

    def close(self):
        self.docker_config.cleanup()

    def aws(self,*args):
        out=run(["aws","--region",self.cfg["region"],"--output","json",*args],env=self.env,timeout=750).stdout
        return json.loads(out) if out.strip() else {}

    def read(self):
        return json.loads(self.state.read_bytes()) if self.state.is_file() else {"completed":{},"images":{},"history":{}}

    def update(self,state):
        save(self.state,state)

    def tf(self, stack, *args, allowed=(0,)):
        directory = self.directory/"terraform"/STACKS[stack]
        return run(["terraform",*args],cwd=directory,env=self.env,timeout=3600,allowed=allowed).stdout

    def code_digest(self):
        files=sorted([p for p in (ROOT/"terraform").rglob("*") if p.is_file()
                      and ".terraform" not in p.parts and (p.suffix==".tf" or p.name==".terraform.lock.hcl")])
        return digest(stable({p.relative_to(ROOT).as_posix():digest(p.read_bytes()) for p in files}))

    def init(self,stack):
        for source in (ROOT/"terraform").rglob("*"):
            if not source.is_file() or ".terraform" in source.parts or not (source.suffix==".tf" or source.name==".terraform.lock.hcl"):
                continue
            dest=self.directory/source.relative_to(ROOT)
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,dest)
        args=["init","-input=false","-lockfile=readonly","-no-color"]
        if stack!="bootstrap":
            cfg=self.cfg
            args += ["-reconfigure",f"-backend-config=bucket={cfg['state']['bucket']}",
                     f"-backend-config=key={cfg['environment']}/{cfg['name']}/{stack}.tfstate",
                     f"-backend-config=region={cfg['region']}", "-backend-config=encrypt=true",
                     f"-backend-config=kms_key_id={cfg['state']['kms_arn']}","-backend-config=use_lockfile=true"]
        self.tf(stack,*args)

    def outputs(self,stack):
        self.init(stack)
        return json.loads(self.tf(stack,"output","-json","contract"))

    def expected(self):
        state=self.read()
        base=self.outputs("foundation")
        data=self.outputs("data") if self.cfg["data"]["enable_rds"] or self.cfg["data"]["enable_efs"] else None
        return state,base,data

    def image_on_registry(self,image,arch):
        need(DIGEST.fullmatch(image), "Runtime requires a verified digest.")
        ecr=re.match(r"(\d{12})\.dkr\.ecr\.([a-z0-9-]+)\.amazonaws\.com/(.+)@(sha256:[0-9a-f]{64})$",image)
        if ecr:
            need(ecr[2]==self.cfg["region"],"This release verifies ECR in the target region.")
            self.aws("ecr","describe-images","--registry-id",ecr[1],"--repository-name",ecr[3],"--image-ids",f"imageDigest={ecr[4]}")
            docker_env=self.registry_env(ecr[1])
        else:
            docker_env=self.env
        run(["docker","pull","--platform",arch,image],env=docker_env,timeout=1200)
        local=run(["docker","image","inspect","--format","{{.Os}}/{{.Architecture}}",image],env=docker_env).stdout.strip()
        need(local==arch,"The resolved image does not match the configured Fargate architecture.")
        image_gate(image, quiet=True)

    def registry_env(self, account):
        registry=f"{account}.dkr.ecr.{self.cfg['region']}.amazonaws.com"
        password=run(["aws","--region",self.cfg["region"],"ecr","get-login-password"],env=self.env).stdout
        binary=tool("docker")
        need(binary,"Docker is required for publishing or verifying images.")
        env={**self.env,"DOCKER_CONFIG":self.docker_config.name}
        login=subprocess.run([binary,"login","--username","AWS","--password-stdin",registry],
                             input=password,capture_output=True,text=True,env=env,timeout=60,check=False)
        need(login.returncode==0, "Container registry login failed.")
        return env

    def publish(self,name):
        s=selection(self.cfg,name)
        need(s["source"]=="build" and not s["image"],"Publishing is for build sources with owned ECR.")
        local=build(self.cfg,name)
        image_gate(local)
        registry=f"{self.cfg['account_id']}.dkr.ecr.{self.cfg['region']}.amazonaws.com/{self.cfg['name']}/{name}"
        env=self.registry_env(self.cfg["account_id"])
        local_id=run(["docker","image","inspect","--format","{{.Id}}",local],env=env).stdout.strip()
        tag="build-"+local_id.removeprefix("sha256:")[:24]
        tag_ref=f"{registry}:{tag}"
        run(["docker","tag",local,tag_ref],env=env)
        repository=registry.split("/",1)[1]
        result=self.aws("ecr","batch-get-image","--repository-name",repository,"--image-ids",f"imageTag={tag}")
        if not result.get("images"):
            run(["docker","push",tag_ref],env=env,timeout=1800)
            result=self.aws("ecr","batch-get-image","--repository-name",repository,"--image-ids",f"imageTag={tag}")
        image=result["images"][0]
        need(json.loads(image["imageManifest"])["config"]["digest"]==local_id,"Existing ECR tag points to different bytes.")
        ref=registry+"@"+image["imageId"]["imageDigest"]
        need(DIGEST.fullmatch(ref),"Registry did not return a valid digest.")
        state=self.read()
        state["images"][name]=ref
        self.update(state)
        return ref

    def paths(self,stack):
        return self.directory/f"{stack}.tfplan", self.directory/f"{stack}.review.json"

    def review(self,stack,path):
        plan=json.loads(self.tf(stack,"show","-json",str(path)))
        changes={}
        for item in plan.get("resource_changes",[]):
            actions=item["change"]["actions"]
            need("delete" not in actions,"Plan includes deletion or replacement; use a separately reviewed recovery procedure.")
            if actions!=["no-op"]:
                changes[item["address"]]=actions
        return changes

    def plan(self,stack,overrides=None,amendments=None):
        config=self.cfg
        state=self.read()
        if stack != "bootstrap":
            self.aws("s3api","head-bucket","--bucket",config["state"]["bucket"],"--expected-bucket-owner",config["account_id"])
        foundation=self.outputs("foundation") if stack in ("data","runtime") else None
        data=None
        if stack=="runtime" and (config["data"]["enable_rds"] or config["data"]["enable_efs"]):
            data=self.outputs("data")

        built = {s["name"] for s in config["services"] if s["source"] == "build" and not s["image"]}
        images={**{k:v for k,v in state["images"].items() if k in built},**(overrides or {})}
        effective=inputs(config,stack,foundation,data,images)
        for name, changes in (amendments or {}).items():
            effective["services"][name].update(changes)
        if stack=="runtime":
            for name,item in effective["services"].items():
                self.image_on_registry(item["image"],platform(item))
        self.init(stack)
        path,receipt=self.paths(stack)
        tfvars=self.directory/f"{stack}.tfvars.json"
        save(tfvars,effective)
        self.tf(stack,"plan","-input=false","-no-color","-lock-timeout=2m","-detailed-exitcode",
                f"-var-file={tfvars}",f"-out={path}",allowed=(0,2))
        metadata={"stack":stack,"sha256":digest(path.read_bytes()),"configuration":digest(stable(config)),
                  "source":self.code_digest(),"account":config["account_id"],"region":config["region"],
                  "environment":config["environment"],"changes":self.review(stack,path)}
        save(receipt,metadata)
        return metadata

    def deploy(self,stack,approval):
        path,receipt=self.paths(stack)
        reviewed=json.loads(receipt.read_bytes())
        cfg=self.cfg
        need(approval and approval==reviewed["sha256"]==digest(path.read_bytes()) and reviewed["stack"]==stack
             and reviewed["configuration"]==digest(stable(cfg)) and reviewed["source"]==self.code_digest()
             and reviewed["account"]==cfg["account_id"] and reviewed["region"]==cfg["region"]
             and reviewed["environment"]==cfg["environment"],"Approval does not match the exact saved plan and identity.")
        self.init(stack)
        need(self.review(stack,path)==reviewed["changes"],"Saved plan changes differ from the review receipt.")
        desired=json.loads((self.directory/f"{stack}.tfvars.json").read_bytes()) if stack=="runtime" else {}
        # Terraform consumes the embedded variables; compare runtime evidence to those bytes.
        if stack=="runtime":
            embedded=json.loads(self.tf(stack,"show","-json",str(path)))["variables"]["services"]["value"]
            need(desired["services"]==embedded,"Runtime evidence differs from the saved plan.")
        self.tf(stack,"apply","-input=false","-no-color","-lock-timeout=2m",str(path))
        if stack=="runtime":
            self.status(desired["services"])
        state=self.read()
        state["completed"][stack]=approval
        for name,service in desired.get("services",{}).items():
            history=state["history"].setdefault(name,[])
            if not history or history[-1]!=service["image"]:
                history.append(service["image"])
            state["images"][name]=service["image"]
        self.update(state)
        return {"status":"verified","stack":stack,"plan_sha256":approval}

    def status(self, expected=None):
        names=list(expected) if expected else [s["name"] for s in self.cfg["services"]]
        checked={}
        for name in names:
            self.aws("ecs","wait","services-stable","--cluster",self.cfg["name"],"--services",name)
            record=self.aws("ecs","describe-services","--cluster",self.cfg["name"],"--services",name)
            need(len(record.get("services",[]))==1 and not record.get("failures"),f"Service {name} not found.")
            service=record["services"][0]
            primary=next((d for d in service["deployments"] if d["status"]=="PRIMARY"),{})
            need(primary.get("rolloutState")=="COMPLETED" and service["runningCount"]==service["desiredCount"],f"{name} has not stabilized.")
            task=self.aws("ecs","describe-task-definition","--task-definition",service["taskDefinition"])
            image=next(c["image"] for c in task["taskDefinition"]["containerDefinitions"] if c["name"]=="app")
            need(not expected or image==expected[name]["image"],f"{name} stabilized on a different digest.")
            checked[name]={"running":service["runningCount"],"image":image}
        return checked

    def scale(self,name,count):
        s=selection(self.cfg,name)
        need(not s["scaling"],"Edit autoscaling limits in YAML for scaled services.")
        need(count is not None and (2 if s["critical"] else 1)<=count<=100,"Invalid desired task count.")
        need(s["desired"] == count, "Set the desired count in YAML first so the reviewed plan and desired state agree.")
        return self.plan("runtime")

    def rollback(self,name):
        service=selection(self.cfg,name)
        history=self.read()["history"].get(name,[])
        need(len(history)>1,"No previously verified application digest is recorded.")
        need(service["source"] == "build" and not service["image"] or service["image"] == history[-2],
             "Set the previous verified digest in YAML before reviewing the rollback plan.")
        return self.plan("runtime",overrides={name:history[-2]})
