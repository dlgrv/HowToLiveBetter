# Deploy (book + API)

Ops artifacts for **dlgrv** (`book.dlgrv.com`, `api.dlgrv.com`).

[GitHub Actions](../.github/workflows/ci.yml) checks PRs and builds the book and API on hosted Ubuntu runners. Only pushes to `main` publish release artifacts. Every two minutes `htlb-delivery.timer` on the VPS starts the worker that verifies and installs them. GitHub does not need SSH access. Keep the old book build timer disabled and do not use the legacy rsync scripts.

See [the release checklist](../docs/pipeline/deploy-book-api.md) for verification, OAuth and rollback policy.

| Path | Purpose |
|------|---------|
| `htlb-api.service` | systemd unit for `htlb-api` |
| `htlb-api.env.example` | Production env template → `/etc/htlb-api.env` |
| `book/publish.py` | Reviewed validator and atomic book publisher, installed separately on the VPS |
| `scripts/indexnow.py` | Sitemap comparison and IndexNow helper |
| `indexnow/` | IndexNow key shipped inside the site artifact |
| `pages-redirect/` | github.io → `book.dlgrv.com` redirect |
| `THIRD_PARTY.md` | PocketBase MIT attribution |

## Not in this repo

- **nginx vhosts and TLS certificates** for `book.dlgrv.com` and `api.dlgrv.com` live in `dlgrv/dlgrv-infra` (private): stacks under `stacks/nginx/`, server configs under `hosts/vps/`. There are no local copies here.
- **Host provisioning and delivery** (packages, users, directories, `htlb-delivery.service` and its timer) are managed in [the private operator guide](https://github.com/dlgrv/dlgrv-infra/tree/main/stacks/htlb-api). This repo has no bootstrap script.
