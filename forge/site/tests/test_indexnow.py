import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "deploy/scripts/deploy-book.sh"
HOST = "https://book.dlgrv.com"


def stage(root, pages, extras=()):
    for route, body in pages.items():
        path = root / route.lstrip("/") / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
    urls = [HOST + route for route in pages]
    entries = "".join(f"<url><loc>{url}</loc></url>" for url in [*urls, *extras])
    (root / "sitemap.xml").write_text(
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>'
    )


@pytest.fixture
def deploy(tmp_path):
    commands = {
        "ssh": """
case "$2" in
  'ls '*) exit 0 ;;
  'python3 '*) if [[ $FAIL == snapshot ]]; then echo '{}'; exit 1; fi ;;
  'mkdir '*|'ln '*) ;;
  *) exit 2 ;;
esac
exec bash -c "$2"
""",
        "rsync": """
echo index.html
echo en/index.html
echo README.md
echo sitemap.xml
if [[ $FAIL == rsync ]]; then exit 23; fi
remote=${!#}
cp -R "$SOURCE" "${remote#*:}"
""",
        "curl": """
while [[ $# -gt 0 ]]; do
  if [[ $1 == -d ]]; then echo "$2" >> requests; break; fi
  shift
done
[[ $FAIL != curl ]]
""",
    }
    for name, command in commands.items():
        file = tmp_path / name
        file.write_text("#!/usr/bin/env bash\nset -eu\n" + command)
        file.chmod(0o700)

    def run(fail=""):
        if (tmp_path / "old").exists():
            (tmp_path / "current").symlink_to(tmp_path / "old")
        env = {
            "PATH": f"{tmp_path}:{Path(sys.executable).parent}:{os.environ['PATH']}",
            "SOURCE": str(tmp_path / "new"),
            "REMOTE_ROOT": str(tmp_path),
            "DEPLOY_HOST": "local.invalid",
            "FAIL": fail,
        }
        result = subprocess.run(
            ["bash", str(SCRIPT)],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == (23 if fail == "rsync" else 0), result.stderr
        requests = tmp_path / "requests"
        return json.loads(requests.read_text()) if requests.exists() else None

    return run


def test_diff_only_changed_added_and_removed_html(tmp_path, deploy):
    old = {"/": "same", "/en/": "same", "/en/chapters/01/": "old", "/ru/chapters/03/": "gone"}
    stage(tmp_path / "old", old, [HOST + "/book/ru/03-old.md"])
    new = {
        "/": "same",
        "/en/": "same",
        "/en/chapters/01/": "new",
        "/en/research/first-aid/": "added",
    }
    stage(tmp_path / "new", new)
    payload = deploy()
    assert sorted(payload["urlList"]) == [
        HOST + "/en/chapters/01/",
        HOST + "/en/research/first-aid/",
        HOST + "/ru/chapters/03/",
    ]


def test_same_html_does_not_ping_on_legacy_migration(tmp_path, deploy):
    pages = {"/": "same", "/en/": "same"}
    stage(tmp_path / "old", pages, [HOST + "/README.md", HOST + "/book/en/01-test.md"])
    stage(tmp_path / "new", pages)
    assert deploy() is None


def test_first_release_only_pings_canonical_sitemap_routes(tmp_path, deploy):
    stage(
        tmp_path / "new",
        {"/": "hub", "/en/": "en", "/en/chapters/01/": "chapter"},
        [HOST + "/login/", HOST + "/en/index.html", "https://other.example/ru/", HOST + "/"],
    )
    payload = deploy()
    assert payload["host"] == "book.dlgrv.com"
    assert payload["keyLocation"] == f"{HOST}/{payload['key']}.txt"
    assert sorted(payload["urlList"]) == [HOST + "/", HOST + "/en/", HOST + "/en/chapters/01/"]


def test_failed_rsync_never_activates_or_notifies(tmp_path, deploy):
    stage(tmp_path / "new", {"/": "hub"})
    assert deploy("rsync") is None
    assert not (tmp_path / "current").is_symlink()


def test_failed_snapshot_does_not_trigger_full_resubmission(tmp_path, deploy):
    stage(tmp_path / "old", {"/": "old"})
    stage(tmp_path / "new", {"/": "new"})
    assert deploy("snapshot") is None
    assert (tmp_path / "current/index.html").read_text() == "new"


def test_empty_sitemap_cannot_announce_bulk_deletion(tmp_path, deploy):
    stage(tmp_path / "old", {"/": "hub", "/en/": "en"})
    stage(tmp_path / "new", {"/": "hub"})
    (tmp_path / "new/sitemap.xml").write_text("<urlset/>")
    assert deploy() is None


def test_indexnow_failure_does_not_fail_deploy(tmp_path, deploy):
    stage(tmp_path / "new", {"/": "hub"})
    assert deploy("curl")["urlList"] == [HOST + "/"]
    assert (tmp_path / "current/index.html").read_text() == "hub"
