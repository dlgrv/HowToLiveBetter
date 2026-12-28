import re
from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[3] / ".github/workflows"


def workflow(name):
    config = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    if True in config:
        config["on"] = config.pop(True)
    return config


def test_static_ci_runs_only_on_prs_and_keeps_api_checks():
    ci = workflow("ci.yml")
    assert set(ci["on"]) == {"pull_request"}
    assert ci["on"]["pull_request"]["branches"] == ["main"]
    assert {"test", "quality", "api"} <= ci["jobs"].keys()


@pytest.mark.parametrize("name", ["ci.yml", "ebooks.yml"])
def test_pr_checks_are_hosted_and_read_only(name):
    config = workflow(name)
    assert config.get("permissions") == {"contents": "read"}
    assert "pull_request" in config["on"]
    assert "pull_request_target" not in config["on"]
    assert "secrets" not in str(config).lower()
    for job_id, job in config["jobs"].items():
        assert job["runs-on"] == "ubuntu-latest"
        assert "environment" not in job
        if (name, job_id) != ("ebooks.yml", "publish"):
            assert job.get("permissions", config["permissions"]) == {"contents": "read"}


@pytest.mark.parametrize("name", ["ci.yml", "ebooks.yml"])
def test_actions_are_pinned_and_checkout_drops_credentials(name):
    for job in workflow(name)["jobs"].values():
        for step in job["steps"]:
            if "uses" in step:
                assert re.fullmatch(r"actions/[a-z-]+@[0-9a-f]{40}", step["uses"])
                if step["uses"].startswith("actions/checkout@"):
                    assert step["with"]["persist-credentials"] is False


def test_ebook_release_skips_workflow_and_pipeline_docs_changes():
    events = workflow("ebooks.yml")["on"]
    assert events["push"]["branches"] == ["main"]
    assert events["push"]["paths"] == ["book/**", "docs/**", "!docs/pipeline/**", "forge/ebook/**"]
    assert ".github/workflows/ebooks.yml" in events["pull_request"]["paths"]


def test_only_main_can_publish_ebooks():
    config = workflow("ebooks.yml")
    assert set(config["on"]) == {"push", "pull_request", "workflow_dispatch"}
    publish = config["jobs"]["publish"]
    assert publish.get("permissions") == {"contents": "write"}
    assert publish["needs"] == "build"
    assert publish["if"] == "github.event_name != 'pull_request' && github.ref == 'refs/heads/main'"
