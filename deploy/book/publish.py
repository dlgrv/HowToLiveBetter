import json
import os
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from deploy.scripts.indexnow import HOST, ORIGIN, manifest

ROOT = Path("/var/www/book.dlgrv.com")
REMOTE = "https://github.com/dlgrv/HowToLiveBetter.git"


def main_sha():
    line = subprocess.check_output(
        ["git", "ls-remote", "--exit-code", REMOTE, "refs/heads/main"], text=True, timeout=30
    )
    sha, ref = line.split()
    if ref != "refs/heads/main" or not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("invalid main ref")
    return sha


def validate(site):
    for path in site.rglob("*"):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f"unsafe path: {path}")
    required = [
        "README.md",
        "assets/v2.css",
        "assets/interactive.js",
        "assets/app.min.js",
        "assets/ui-v8/controls.css",
        "assets/ui-v8/glass-layer.js",
    ]
    routes = ("/", "/ar/", "/en/", "/es/", "/id/", "/pt/", "/ru/", "/zh/")
    required.extend(route[1:] + "index.html" for route in routes)
    # Legacy bookmarks must resolve, but redirects are not canonical sitemap entries.
    for route in routes[1:]:
        required.extend(f"{route[1:]}chapters/{n:02}/index.html" for n in range(1, 36))
    if not any((site / "book").glob("*.md")) or any(
        not (site / name).is_file() or not (site / name).stat().st_size for name in required
    ):
        raise ValueError("incomplete book")
    items = json.loads((site / "updates.json").read_text())["items"]
    if not isinstance(items, dict) or not items:
        raise ValueError("missing update history")
    keys = [p for p in site.glob("*.txt") if re.fullmatch("[0-9a-f]{32}", p.stem)]
    if len(keys) != 1 or keys[0].read_text().strip() != keys[0].stem:
        raise ValueError("invalid IndexNow key")
    pages = manifest(site)
    if pages.keys() != {ORIGIN + route for route in routes}:
        raise ValueError("unexpected sitemap routes")
    return keys[0].stem, pages


JOURNAL = ".htlb-cutover.json"
RELEASE = re.compile(r"[0-9]{8}T[0-9]{6}Z(?:-[a-f0-9]{40})?")


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def check_https(site):
    for route in ("/", "/en/"):
        response = subprocess.check_output(
            [
                "curl",
                "-qfsS",
                "--noproxy",
                "*",
                "--resolve",
                f"{HOST}:443:127.0.0.1",
                "--max-time",
                "10",
                "--write-out",
                "%{http_code}",
                ORIGIN + route,
            ],
            timeout=15,
        )
        if response != (site / route[1:] / "index.html").read_bytes() + b"200":
            raise ValueError(f"unexpected local HTTPS response for {route}")


def current_name(root):
    link = root / "current"
    target = link.resolve()
    releases = root / "releases"
    if (
        releases.is_symlink()
        or not link.is_symlink()
        or target.parent != releases
        or not target.is_dir()
    ):
        raise ValueError("current changed or invalid")
    return target.name


def recover(root):
    # The timer serializes this with publish(). Never overwrite a manual switch.
    journal = root / JOURNAL
    if journal.is_symlink():
        raise ValueError("unsafe cutover journal")
    if not journal.exists():
        return
    previous, candidate = json.loads(journal.read_bytes())
    if not re.fullmatch(r"[A-Za-z0-9_-]+", previous) or not RELEASE.fullmatch(candidate):
        raise ValueError("invalid cutover journal")
    target = root / "releases" / previous
    current = current_name(root)
    if target.is_symlink() or not target.is_dir() or current not in (candidate, previous):
        raise ValueError("unexpected release during recovery")
    if current == candidate:
        with TemporaryDirectory(dir=root) as temp:
            link = Path(temp) / "restore"
            link.symlink_to(target)
            link.replace(root / "current")
        sync_dir(root)
        print(f"Rolled back book to {previous}", flush=True)
    journal.unlink()
    sync_dir(root)


def publish(root, site, sha, previous, tip, probe=None):
    releases = root / "releases"
    current = root / "current"
    journal = root / JOURNAL
    if (
        not re.fullmatch("[0-9a-f]{40}", sha)
        or not re.fullmatch(r"[A-Za-z0-9_-]+", previous)
        or releases.is_symlink()
        or site.is_symlink()
    ):
        raise ValueError("unsafe release path")
    name = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ-") + sha
    with TemporaryDirectory(dir=releases) as temp:
        stage = Path(temp) / "site"
        shutil.copytree(site, stage, symlinks=True, copy_function=shutil.copyfile)
        key, pages = validate(stage)
        link = Path(temp) / "current"
        link.symlink_to(releases / name)
        if tip() != sha:
            raise ValueError("main changed during build")
        if current_name(root) != previous:
            raise ValueError("current changed during build")
        stage.rename(releases / name)
        sync_dir(releases)
        intent = Path(temp) / "intent"
        with intent.open("x") as f:
            json.dump([previous, name], f)
            f.flush()
            os.fsync(f.fileno())
        journal.hardlink_to(intent)
        sync_dir(root)
        try:
            link.replace(current)
            sync_dir(root)
            if probe:
                probe(releases / name)
        except Exception:
            recover(root)
            raise
        journal.unlink()
        sync_dir(root)
    print(f"Published {name}, previous {previous}", flush=True)
    return key, pages


def notify(previous, key, pages):
    try:
        old = manifest(previous)
        urls = sorted(url for url in old.keys() | pages.keys() if old.get(url) != pages.get(url))
        if urls:
            payload = {
                "host": HOST,
                "key": key,
                "keyLocation": f"{ORIGIN}/{key}.txt",
                "urlList": urls,
            }
            subprocess.run(
                [
                    "curl",
                    "-fsS",
                    "--max-time",
                    "30",
                    "--json",
                    "@-",
                    "https://api.indexnow.org/indexnow",
                ],
                input=json.dumps(payload),
                text=True,
                check=True,
                stdout=subprocess.DEVNULL,
            )
    except (OSError, subprocess.CalledProcessError, SystemExit) as exc:
        print(f"IndexNow skipped: {exc}")


def pending(previous, sha):
    return not previous.endswith("-" + sha)


def prune(root, previous):
    releases = root / "releases"
    owned = sorted(
        path
        for path in releases.iterdir()
        if re.fullmatch(r"\d{8}T\d{6}Z-[a-f0-9]{40}", path.name)
        and not path.is_symlink()
        and path.is_dir()
    )
    for path in owned[:-5]:
        if path.name != previous and path != (root / "current").resolve(strict=True):
            shutil.rmtree(path)


if __name__ == "__main__":
    if sys.argv[1:] == ["recover"]:
        recover(ROOT)
    elif len(sys.argv) == 3 and sys.argv[1] == "validate":
        validate(Path(sys.argv[2]))
    elif sys.argv[1:] == ["plan"]:
        active = current_name(ROOT)
        if not RELEASE.fullmatch(active):
            sys.exit("Unexpected current release")
        revision = main_sha()
        if pending(active, revision):
            print(revision, active, REMOTE)
    else:
        _, output, revision, old_name = sys.argv
        if not RELEASE.fullmatch(old_name):
            sys.exit("Unexpected previous release")
        result = publish(ROOT, Path(output), revision, old_name, main_sha, check_https)
        notify(ROOT / "releases" / old_name, *result)
        prune(ROOT, old_name)
