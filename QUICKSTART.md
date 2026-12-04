# Quick start

1. Compare the downloaded ZIP SHA-256 with `dist/checksums.sha256` obtained separately. Extract in a new directory.
2. Run `bash scripts/install.sh` on Linux or `pwsh -File scripts/install.ps1` on Windows. Use `.venv/bin/python` or `.venv\Scripts\python.exe` for the remaining commands. The installer verifies runtime wheels against hashes.
3. Run `python -m container_platform configure --profile starter` or choose the profile with `--interactive`. Subsequent configuration preserves existing YAML. To replace settings, edit your own copy of `config/platform.local.yaml`.
4. Run `python -m container_platform preflight` and `python -m container_platform validate`. With Terraform installed, `validate --full` runs backend-disabled mock plans, syntax and formatting checks.
5. Run `python scripts/install_tools.py trivy tflint gitleaks syft actionlint` for pinned native tools. Run `python -m container_platform build --service api` on a host with a Linux Docker engine, then `python -m container_platform scan --service api`.
6. See [the buyer deployment guide](docs/DEPLOYMENT.md) when an AWS account owner has independently authorized real use.
