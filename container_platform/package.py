"""Deterministic ZIP and fail-closed archive verification."""
import re
from hashlib import sha256
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from .common import ROOT, Problem

TREES={".github","architecture","assets","config","container_platform","docs","examples","policies",
       "profiles","scripts","security","terraform","tests"}
ROOT_ITEMS={"COMMERCIAL-BRIEF.es.md",".gitattributes",".gitignore","pyproject.toml","requirements.txt","manifest.json","versions.lock","Makefile","LICENSE"}
TYPES={".md",".py",".yaml",".yml",".json",".tf",".hcl",".svg",".png",".ps1",".sh",".rego",".mmd",".toml",".txt"}
IGNORE={".terraform",".git",".venv",".tools",".platform","dist","__pycache__","platform.local.yaml"}
REQUIRED={"README.md","README.es.md","manifest.json","container_platform/cli.py","terraform/bootstrap/main.tf",
          "terraform/stacks/foundation/main.tf","terraform/stacks/data/main.tf","terraform/stacks/runtime/main.tf"}


def permitted(name):
    path=PurePosixPath(name)
    if not name or path.is_absolute() or path.as_posix()!=name or ":" in name or "\\" in name:
        return False
    if any(p in IGNORE or p==".." or p.endswith(("."," ")) or re.search(r"\.(tfstate|tfvars|tfplan)(\.|$)",p) for p in path.parts):
        return False
    if path.parts[0]=="config" and name not in {"config/platform.example.yaml","config/schema.json"}:
        return False
    if len(path.parts)==1:
        return name in ROOT_ITEMS or (path.suffix==".md" and (path.stem.isupper() or name=="README.es.md"))
    return path.parts[0] in TREES and (path.suffix in TYPES or path.name in {"Dockerfile",".dockerignore"})


def inventory():
    result={}
    def collect(folder):
        for item in folder.iterdir():
            name=item.relative_to(ROOT).as_posix()
            if item.is_symlink() or not item.resolve().is_relative_to(ROOT):
                continue
            if item.is_dir() and item.name not in IGNORE and not item.name.startswith("."):
                collect(item)
            elif item.is_file() and permitted(name):
                result[name]=item.read_bytes()
    for item in ROOT.iterdir():
        if item.is_symlink():
            continue
        if item.is_dir() and item.name in TREES:
            collect(item)
        elif item.is_file() and permitted(item.name):
            result[item.name]=item.read_bytes()
    return result


def verify(path, extract=None):
    with ZipFile(path) as archive:
        names=archive.namelist()
        if len(set(names))!=len(names) or archive.testzip() or not REQUIRED.issubset(names) or "CONTENTS.sha256" not in names:
            raise Problem("Invalid or incomplete ZIP.")
        hashes={}
        for line in archive.read("CONTENTS.sha256").decode().splitlines():
            checksum,name=line.split("  ",1)
            if name in hashes or not (permitted(name) or name=="SBOM.spdx.json") or not re.fullmatch("[0-9a-f]{64}",checksum):
                raise Problem("Invalid checksum manifest entry.")
            hashes[name]=checksum
        if set(names)!=(set(hashes)|{"CONTENTS.sha256"}):
            raise Problem("Archive inventory differs from manifest.")
        for name,checksum in hashes.items():
            if sha256(archive.read(name)).hexdigest()!=checksum:
                raise Problem(f"Checksum mismatch: {name}")
        if extract:
            if extract.is_symlink() or (extract.exists() and any(extract.iterdir())):
                raise Problem("Use a clean extraction directory.")
            archive.extractall(extract)


def package(output, sbom=None):
    files=inventory()
    if sbom:
        import json
        content=sbom.read_bytes()
        info=json.loads(content)
        if info.get("spdxVersion")!="SPDX-2.3" or not info.get("creationInfo",{}).get("creators"):
            raise Problem("A real SPDX 2.3 SBOM is required.")
        files["SBOM.spdx.json"]=content
    files["CONTENTS.sha256"]="".join(f"{sha256(value).hexdigest()}  {name}\n" for name,value in sorted(files.items())).encode()
    output.mkdir(parents=True,exist_ok=True)
    target=output/"aws-container-platform-v1.0.0.zip"
    with NamedTemporaryFile(dir=output,delete=False) as stream:
        staged=Path(stream.name)
    try:
        with ZipFile(staged,"w",compression=ZIP_STORED) as archive:
            for name,value in sorted(files.items()):
                info=ZipInfo(name,(1980,1,1,0,0,0))
                info.create_system=3
                info.external_attr=(0o100755 if name.endswith(".sh") else 0o100644)<<16
                archive.writestr(info,value)
        verify(staged)
        staged.replace(target)
    finally:
        staged.unlink(missing_ok=True)
    checksum=sha256(target.read_bytes()).hexdigest()
    (output/"checksums.sha256").write_bytes(f"{checksum}  {target.name}\n".encode())
    return target
