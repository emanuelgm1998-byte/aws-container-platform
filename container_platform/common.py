"""Local I/O and isolated subprocesses."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / ".platform"
STACKS = {"bootstrap": "bootstrap", **{x: f"stacks/{x}" for x in ("foundation", "data", "runtime")}}

class Problem(Exception):
    pass


def stable(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stage = Path(stream.name)
        stream.write(stable(value))
    try:
        stage.replace(path)
    finally:
        stage.unlink(missing_ok=True)


def tool(name):
    local = ROOT / ".tools/bin" / (Path(name).name + (".exe" if os.name == "nt" else ""))
    return str(local) if local.is_file() else shutil.which(name)


def run(args, *, cwd=ROOT, env=None, timeout=300, allowed=(0,), capture=True):
    exe = tool(args[0])
    if not exe or Path(exe).suffix.lower() in {".cmd", ".bat", ".ps1"}:
        raise Problem(f"Native executable required: {args[0]}")
    result = subprocess.run([exe, *args[1:]], cwd=cwd, env=env, timeout=timeout, check=False,
                            capture_output=capture, text=True, encoding="utf-8", errors="replace")
    if result.returncode not in allowed:
        raise Problem(f"{args[0]} exited with code {result.returncode}.")
    return result


def isolated(directory, *, cloud=False):
    directory.mkdir(parents=True, exist_ok=True)
    blank = directory / "empty.ini"
    blank.touch()
    settings = directory / "terraform.rc"
    settings.write_text("disable_checkpoint = true\n", encoding="utf-8")
    prefix = ("AWS_", "TF_", "GITHUB_", "ACTIONS_")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(prefix)}
    env.update(AWS_CONFIG_FILE=str(blank), AWS_SHARED_CREDENTIALS_FILE=str(blank), BOTO_CONFIG=str(blank),
               AWS_EC2_METADATA_DISABLED="true", AWS_PAGER="", TF_CLI_CONFIG_FILE=str(settings),
               TF_IN_AUTOMATION="1", TF_INPUT="0")
    if cloud:
        keys = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN")
        if not all(os.environ.get(k) for k in keys):
            raise Problem("Provide an authorized short-lived AWS session.")
        env.update({k: os.environ[k] for k in keys})
    else:
        env.update(AWS_ENDPOINT_URL="http://127.0.0.1:1", AWS_ENDPOINT_URL_STS="http://127.0.0.1:1")
    return env
