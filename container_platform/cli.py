"""Cross-platform CLI for the ECS Fargate delivery lifecycle."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import BadZipFile

import yaml

from . import __version__
from .common import ROOT, STACKS, WORK, Problem, isolated, run, save, stable
from .configuration import inputs, load, need
from .deployment import Deployment, build, gate, image_gate, local_image, selection
from .package import package, verify

DEFAULT = ROOT/"config/platform.local.yaml"
COMMANDS = {
    "install":"Install hash-locked Python dependencies in a local venv", "configure":"Validate YAML and generate stack inputs",
    "capacity":"Summarize configured task ranges and CPU and memory reservations",
    "preflight":"Inspect local tools without AWS calls", "validate":"Run local validation and optionally Terraform mocks",
    "build":"Build an application image locally", "scan":"Scan a local image or saved archive",
    "plan":"Create an AWS plan for explicit approval", "deploy":"Apply the exact reviewed plan",
    "publish":"Build, scan and publish an immutable ECR image", "status":"Verify service stability",
    "scale":"Prepare a reviewed plan for a fixed task count", "rollback":"Prepare a reviewed plan for a prior healthy digest",
    "report":"Read local test evidence and checkpoints", "package":"Build or verify the deterministic ZIP", "version":"Print version",
}
CLOUD={"plan","deploy","publish","status","scale","rollback"}


def parser():
    app=argparse.ArgumentParser(prog="python -m container_platform")
    commands=app.add_subparsers(dest="command",required=True)
    for command, help_text in COMMANDS.items():
        p=commands.add_parser(command,help=help_text,description=help_text)
        p.add_argument("--json-log",action="store_true",help="Emit structured diagnostic errors.")
        if command not in ("version","install","preflight","package"):
            p.add_argument("--config",type=Path,default=DEFAULT)
        if command in CLOUD:
            p.add_argument("--confirm-account")
        if command in ("plan","deploy"):
            p.add_argument("--stack",choices=STACKS,default="runtime")
        if command=="deploy":
            p.add_argument("--approve-plan")
        if command in ("build","publish","scale","rollback","scan"):
            p.add_argument("--service",required=command!="scan")
        if command=="scale":
            p.add_argument("--count",type=int,required=True)
        if command=="configure":
            p.add_argument("--profile",choices=("starter","professional","enterprise"))
            p.add_argument("--interactive",action="store_true")
            p.add_argument("--dry-run",action="store_true")
        if command=="install":
            p.add_argument("--dry-run",action="store_true")
        if command=="validate":
            p.add_argument("--full",action="store_true")
        if command=="scan":
            group=p.add_mutually_exclusive_group()
            group.add_argument("--image")
            group.add_argument("--image-archive",type=Path)
        if command=="package":
            p.add_argument("--output",type=Path,default=ROOT/"dist")
            p.add_argument("--sbom",type=Path)
            p.add_argument("--verify",type=Path)
            p.add_argument("--extract",type=Path)
    return app


def install(dry_run):
    need(sys.platform.startswith("linux") or sys.platform=="win32","Use Windows or Linux.")
    need((3,10)<=sys.version_info[:2]<(3,15),"Use Python 3.10â€“3.14.")
    venv=ROOT/".venv"
    python=venv/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    if not dry_run:
        if not python.is_file():
            run([sys.executable,"-m","venv",str(venv)],timeout=300,capture=False)
        run([str(python),"-m","pip","--isolated","install","--require-hashes","--disable-pip-version-check",
             "--no-cache-dir","--index-url","https://pypi.org/simple","-r",str(ROOT/"requirements.txt")],timeout=600,capture=False)
    return {"interpreter":str(python),"dry_run":dry_run}


def configure(args):
    selected=args.profile or "starter"
    if args.interactive:
        need(sys.stdin.isatty() and not args.profile,"Interactive configuration requires a terminal and no --profile.")
        selected=input("Profile [starter/professional/enterprise]: ").strip() or "starter"
        need(selected in ("starter","professional","enterprise"),"Unknown profile.")
    if args.config.exists():
        need(not (args.profile or args.interactive),"Edit the profile in the existing YAML; configure preserves the file.")
        cfg=load(args.config)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            seed=Path(tmp)/"candidate.yaml"
            seed.write_text(f"profile: {selected}\n",encoding="utf-8")
            cfg=load(seed)
            if not args.dry_run:
                args.config.parent.mkdir(parents=True,exist_ok=True)
                with args.config.open("xb") as target:
                    target.write(seed.read_bytes())
    if not args.dry_run:
        save(WORK/"generated/foundation.tfvars.json",inputs(cfg,"foundation"))
        save(WORK/"generated/bootstrap.tfvars.json",inputs(cfg,"bootstrap"))
    return {"profile":cfg["profile"],"mode":cfg["mode"],"services":len(cfg["services"]),"dry_run":args.dry_run}


def preflight():
    local={"python":sys.version.split()[0]}
    for name,args in {"terraform":["version","-json"],"aws":["--version"],"docker":["version","--format","{{.Server.Version}}"],
                      "trivy":["--version"],"syft":["version"],"gitleaks":["version"]}.items():
        try:
            run([name,*args],env=isolated(WORK/"local-env"),timeout=20)
            local[name]="available"
        except (Problem,subprocess.TimeoutExpired):
            local[name]="unavailable"
    return local


def validate(cfg, full):
    from jsonschema import Draft202012Validator
    Draft202012Validator.check_schema(json.loads((ROOT/"config/schema.json").read_bytes()))
    for profile in ("starter","professional","enterprise"):
        load(ROOT/f"profiles/{profile}.yaml")
    checks={"configuration":"passed","profiles":"passed"}
    with tempfile.TemporaryDirectory(prefix="container-validation-") as tmp:
        folder=Path(tmp)
        env=isolated(folder)
        run([sys.executable,"-m","unittest","discover","-s","tests"],env=env,capture=False)
        checks["unit tests"]="passed"
        if full:
            run(["terraform","fmt","-check","-recursive","terraform"],env=env,capture=False)
            checks["terraform format"]="passed"
            for name,relative in STACKS.items():
                path = ROOT/"terraform"/relative
                local={**env,"TF_DATA_DIR":str(folder/name)}
                for command in (["init","-backend=false","-lockfile=readonly","-no-color"],["validate","-no-color"],["test","-no-color"]):
                    run(["terraform",*command],cwd=path,env=local,capture=False,timeout=600)
                    checks[f"{name}: {command[0]}"]="passed"
    save(WORK/"validation.json",checks)
    return checks


def execute(args):
    action=args.command
    if action=="version":
        return __version__
    if action=="install":
        return install(args.dry_run)
    if action=="preflight":
        return preflight()
    if action=="package":
        need(not args.extract or args.verify,"--extract requires --verify.")
        if args.verify:
            verify(args.verify,args.extract)
            return {"archive":str(args.verify),"valid":True}
        return str(package(args.output,args.sbom))
    if action=="configure":
        return configure(args)
    path=ROOT/"config/platform.example.yaml" if args.config==DEFAULT and not DEFAULT.exists() else args.config
    cfg=load(path)
    if action == "capacity":
        from .capacity import summarize
        return summarize(cfg["services"])
    if action=="validate":
        return validate(cfg,args.full)
    if action=="build":
        return build(cfg,args.service)
    if action=="scan":
        image=args.image_archive or args.image or local_image(cfg,selection(cfg,args.service))
        image_gate(image,archive=args.image_archive is not None)
        return {"security_gate":"passed"}
    if action=="report":
        local=WORK/"validation.json"
        receipt=WORK/"deployment"/cfg["account_id"]/cfg["region"]/cfg["environment"]/cfg["name"]/"checkpoint.json"
        return {"mode":cfg["mode"],"validation":json.loads(local.read_bytes()) if local.exists() else {},
                "deployment":json.loads(receipt.read_bytes()) if receipt.exists() else {}}
    gate(cfg,args.confirm_account)
    d=Deployment(cfg,args.confirm_account)
    try:
        if action=="plan":
            return d.plan(args.stack)
        if action=="deploy":
            return d.deploy(args.stack,args.approve_plan)
        if action=="publish":
            return d.publish(args.service)
        if action=="scale":
            return d.scale(args.service,args.count)
        if action=="rollback":
            return d.rollback(args.service)
        return d.status()
    finally:
        d.close()


def main(argv=None):
    args=parser().parse_args(argv)
    try:
        output=execute(args)
    except (Problem,OSError,ValueError,KeyError,TypeError,yaml.YAMLError,BadZipFile,subprocess.TimeoutExpired) as exc:
        entry={"level":"error","command":args.command,"message":str(exc)}
        print(stable(entry).decode().strip() if args.json_log else f"Error: {exc}",file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    print(output if isinstance(output,str) else stable(output).decode().strip())
    return 0
