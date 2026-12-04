"""Load customer-owned YAML and emit no config or credential values."""
from pathlib import Path
import os
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from container_platform.configuration import load, need  # noqa: E402

target=Path(os.environ["RUNNER_TEMP"])/"platform.yaml"
target.write_text(os.environ["CONTAINER_PLATFORM_YAML"],encoding="utf-8")
config=load(target)
need(config["mode"]=="deployment" and config["github"] and
     config["github"]["repository"]==os.environ["GITHUB_REPOSITORY"] and
     "refs/heads/"+config["github"]["branch"]==os.environ["GITHUB_REF"],
     "Deployment YAML, OIDC repository and branch must match.")

need(config["account_id"]==os.environ["CONTAINER_ACCOUNT"] and
     config["region"]==os.environ["CONTAINER_REGION"] and
     config["github"]["environment"]==os.environ["CONTAINER_ENVIRONMENT"],
     "The approved account, region and GitHub environment must match deployment YAML.")
