import hashlib
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

HOST = "book.dlgrv.com"
ORIGIN = f"https://{HOST}"
ROUTE = re.compile(r"/(?:[a-z]{2}/(?:chapters/[0-9]{2}/|research/[a-z0-9-]+/)?)?")


def manifest(root: Path) -> dict[str, str]:
    sitemap = ET.ElementTree(file=root / "sitemap.xml")
    pages = {}
    for loc in sitemap.iterfind("{*}url/{*}loc"):
        url = (loc.text or "").strip()
        route = url.removeprefix(ORIGIN)
        if url.startswith(ORIGIN) and ROUTE.fullmatch(route):
            html = root / route[1:] / "index.html"
            pages[url] = hashlib.sha256(html.read_bytes()).hexdigest()
    if not pages:
        sys.exit("indexnow: no canonical HTML in sitemap")
    return pages


def main():
    root = Path(sys.argv[1])
    if len(sys.argv) == 2:
        print(json.dumps(manifest(root) if root.exists() else {}))
        return

    key = sys.argv[2]
    old = json.load(sys.stdin)
    new = manifest(root)
    urls = sorted(url for url in old.keys() | new.keys() if old.get(url) != new.get(url))
    if urls:
        print(
            json.dumps(
                {"host": HOST, "key": key, "keyLocation": f"{ORIGIN}/{key}.txt", "urlList": urls}
            )
        )


if __name__ == "__main__":
    main()
