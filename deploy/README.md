# Deploy (book + API)

Ops artifacts for **dlgrv** (`book.dlgrv.com`, `api.dlgrv.com`).

Full checklist, secrets, OAuth, and rollback policy: [docs/pipeline/deploy-book-api.md](../docs/pipeline/deploy-book-api.md).

| Path | Purpose |
|------|---------|
| `htlb-api.service` | systemd unit for `htlb-api` |
| `htlb-api.env.example` | Production env template → `/etc/htlb-api.env` |
| `book/` | VPS timer, offline build and atomic publication from `main` |
| `scripts/deploy-book.sh` | Emergency rsync of `.publish/` to the book docroot |
| `scripts/deploy-api.sh` | Binary release, backup, health, rollback |
| `indexnow/` | IndexNow key shipped inside the Pages artifact |
| `pages-redirect/` | github.io → `book.dlgrv.com` redirect |
| `THIRD_PARTY.md` | PocketBase MIT attribution |

## Not in this repo

- **nginx vhosts and TLS certificates** for `book.dlgrv.com` and `api.dlgrv.com` live in `dlgrv/dlgrv-infra` (private): stacks under `stacks/nginx/`, server configs under `hosts/vps/`. There are no local copies here.
- **Host provisioning** (packages, users, directories) is also done from `dlgrv/dlgrv-infra`; this repo has no bootstrap script.

**Order:** copy and edit `/etc/htlb-api.env` (never commit) → `deploy-api.sh` → enable the book timer.
