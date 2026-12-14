"""Credential isolation, configuration, installer safety and packaging."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from container_platform.cli import main
from container_platform.common import ROOT, Problem, isolated, stable
from container_platform.configuration import check, inputs, load
from container_platform.deployment import Deployment
from container_platform.package import package, verify


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name)
        self.path=self.folder/"platform.yaml"
        self.path.write_text("profile: professional\n",encoding="utf-8")
        self.config=load(self.path)

    def test_profiles(self):
        for name in ("starter","professional","enterprise"):
            c=load(ROOT/f"profiles/{name}.yaml")
            self.assertEqual(c["profile"],name)
            self.assertEqual(c["mode"],"development")
            self.assertEqual(stable(inputs(c,"foundation")),stable(inputs(c,"foundation")))

    def test_config_duplicate_key(self):
        self.path.write_text("profile: starter\nprofile: professional",encoding="utf-8")
        with self.assertRaises(Problem):
            load(self.path)

    def test_cloud_gate_precedes_every_process(self):
        for command,flags in {
            "plan":[],"deploy":[],"status":[],"publish":["--service","api"],
            "rollback":["--service","api"],"scale":["--service","api","--count","2"],
        }.items():
            with self.subTest(command=command), patch("container_platform.deployment.run") as command_run:
                with contextlib.redirect_stderr(io.StringIO()) as output:
                    result=main([command,"--config",str(self.path),*flags])
                self.assertEqual(result,2)
                self.assertIn("Development Mode",output.getvalue())
                command_run.assert_not_called()

    def test_credential_scrubbing(self):
        with patch.dict(os.environ,{"AWS_PROFILE":"dummy","AWS_SESSION_TOKEN":"dummy","TF_CLI_ARGS":"dummy"}):
            env=isolated(self.folder/"environment")
        self.assertTrue(all(k not in env for k in ("AWS_PROFILE","AWS_SESSION_TOKEN","TF_CLI_ARGS")))
        self.assertEqual(env["AWS_EC2_METADATA_DISABLED"],"true")

    def test_cpu_and_scaling(self):
        self.config["services"][0]["memory"]=999
        with self.assertRaisesRegex(Problem,"Fargate"):
            check(self.config)
        self.config["services"][0].update(memory=512,scaling={"minimum": 4, "maximum": 2, "cpu_target": 60})
        with self.assertRaisesRegex(Problem,"autoscaling"):
            check(self.config)

    def test_incompatible_network_and_missing_image(self):
        self.config["services"][0].update(source="prebuilt",image="")
        with self.assertRaisesRegex(Problem,"digest"):
            check(self.config)
        self.config["services"][0]["image"]="docker.io/python@sha256:"+"0"*64
        with self.assertRaisesRegex(Problem,"ECR"):
            check(self.config)

    def test_routes_need_certificate_and_disjoint_matches(self):
        c=self.config
        c["network"]["enable_public"]=True
        c["alb"].update(mode="public",logging_bucket="logs",cidrs=["192.0.2.0/24"])
        c["services"][0]["route"]={"priority":1,"paths":["/api/*"],"hosts":[]}
        with self.assertRaisesRegex(Problem,"ACM"):
            check(c)
        c["alb"]["certificate_arn"]="arn:aws:acm:us-east-1:111122223333:certificate/example"
        c["services"].append({**c["services"][0],"name":"worker","route":{"priority":2,"paths":["/api/v1"],"hosts":[]}})
        with self.assertRaisesRegex(Problem,"Conflicting"):
            check(c)

    def test_secret_references(self):
        self.config["services"][0]["secrets"]={"DB_PASSWORD":"ordinary-string"}
        with self.assertRaisesRegex(Problem,"Secrets Manager"):
            check(self.config)

    def test_replacements_require_separate_path(self):
        d=Deployment.__new__(Deployment)
        d.tf=lambda *args:json.dumps({"resource_changes":[{"address":"test","change":{"actions":["delete","create"]}}]})
        with self.assertRaisesRegex(Problem,"deletion"):
            d.review("runtime",self.folder/"plan")

    def test_package(self):
        first=package(self.folder/"one")
        second=package(self.folder/"two")
        self.assertEqual(first.read_bytes(),second.read_bytes())
        verify(first,self.folder/"new")
        self.assertTrue((self.folder / "new/COMMERCIAL-BRIEF.es.md").is_file())
        self.assertTrue((self.folder/"new/terraform/stacks/runtime/main.tf").is_file())


if __name__=="__main__":
    unittest.main()
