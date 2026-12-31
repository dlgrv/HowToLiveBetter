# Deploy: book.dlgrv.com + api.dlgrv.com

Ops checklist for the interactive book stack (fork dlgrv). Product decisions live in [interactive-site-ideas.md](interactive-site-ideas.md).

## Hosts

| Host | Role |
|------|------|
| `https://book.dlgrv.com` | Static book (nginx → `/var/www/book.dlgrv.com/current`) |
| `https://book.dlgrv.com/login/` | Sign-in page (Google/GitHub); `?next=` returns to the book URL after OAuth |
| `https://api.dlgrv.com` | `htlb-api` (Go + PocketBase) behind nginx → `127.0.0.1:8090` |
| `https://dlgrv.github.io/HowToLiveBetter/` | Permanent redirect → `book.dlgrv.com` (deep links preserved via 404.html JS) |

Cloudflare DNS-only records for `book` and `api` point at the VPS (SSH alias `dlgrv`). The private `dlgrv/dlgrv-infra` repository owns nginx and TLS (`stacks/nginx/`, `hosts/vps/`), as well as the [delivery worker and operator guide](https://github.com/dlgrv/dlgrv-infra/tree/main/stacks/htlb-api).

## Repo layout

- [`api/`](../../api/) — Go module (`htlb-api`), custom routes `/api/htlb/v1`
- [`deploy/`](../../deploy/) — API service definition, book publisher, IndexNow helper and third-party notices
- [GitHub Actions](../../.github/workflows/ci.yml) — checks and release builds. Ebook publishing and the GitHub Pages redirect are independent.

## Local API

```bash
make api-dev          # go run … serve --http=127.0.0.1:8090 --dir=api/.local/pb_data
make api-test
make api-lint
```

Env (see `deploy/htlb-api.env.example`):

- `HTLB_CORS_ORIGINS` — comma list, e.g. `https://book.dlgrv.com,http://127.0.0.1:8000`
- `HTLB_GUEST_TTL_HOURS` — default `2160` (90d)
- `HTLB_VOTE_SALT` — server secret for useful fingerprints
- PocketBase encryption: `--encryptionEnv=HTLB_PB_ENCRYPTION` (32-char key in that env)

## Guest sync contract

- Long-lived token in `localStorage` key `htlb_sync_token`
- Header: `X-HTLB-Sync: <token>` (never `Authorization`)
- Cross-device sync is via OAuth account only (Google/GitHub); guest token stays on the browser until merge
- OAuth user uses `Authorization: Bearer <pb jwt>`; on login call `POST /api/htlb/v1/merge` with guest token in `X-HTLB-Sync`

## OAuth (manual, once)

1. GitHub OAuth App + Google Cloud OAuth client
2. Redirect URI: `https://api.dlgrv.com/api/oauth2-redirect`
3. Enable only Google + GitHub in PocketBase admin (`/_/`); disable password auth
4. Keep `/_/` publicly reachable in the vhost (config in `dlgrv/dlgrv-infra`) — OAuth completion loads `/_/#/auth/oauth2-*` in the popup (admin actions still need a superuser)

Provision the first PocketBase superuser and OAuth credentials securely on the host. Keep `/etc/htlb-api.env`, OAuth client secrets and encryption keys out of Git and release artifacts.

## Release flow

1. Open a PR to `main`. The `test` workflow runs checks and builds on standard GitHub-hosted `ubuntu-latest` runners. PRs cannot publish production releases.
2. Squash-merge a green PR. The push to `main` runs the workflow again. It uploads `site-<sha>-<attempt>` (contents of `.publish/`) and `api-<sha>-<attempt>` (Linux `htlb-api`). The workflow does not connect over SSH or need production credentials.
3. On `dlgrv`, `htlb-delivery.timer` runs `htlb-delivery.service` every two minutes. The worker checks the current `main` revision and successful push run, verifies the matching artifacts and publishes on the host. A green GitHub check alone does not prove publication.

The worker is installed at `/opt/htlb-delivery/delivery.py`; its state is in `/var/lib/htlb-delivery`. Keep the old `htlb-book-ci.timer` disabled. Do not run the legacy SSH/rsync scripts alongside the worker. For installation and updates follow the [private operator guide](https://github.com/dlgrv/dlgrv-infra/tree/main/stacks/htlb-api).

**Book.** Install the reviewed [publisher](../../deploy/book/publish.py) and [IndexNow helper](../../deploy/scripts/indexnow.py) separately in `/opt/htlb-book-ci`, not from a downloaded build. The publisher runs as `deployer`, validates the site, sitemap, history, remote SHA and current release, then replaces `current` atomically. IndexNow is best effort. The five newest automatic releases and the previous release are retained; legacy directories are not pruned.

**API.** Keep `htlb-api.service` running as `htlb` with its existing working directory `/opt/htlb-api` and writable `pb_data`. Back up PocketBase privately before switching binaries. Require API changes and migrations to remain compatible with the previous binary. Plan incompatible migrations separately with a maintenance window and a tested recovery procedure.

## Verify production

```bash
git ls-remote origin refs/heads/main
ssh dlgrv 'systemctl list-timers htlb-delivery.timer; systemctl show htlb-delivery.service -p Result; journalctl -u htlb-delivery.service -n 25 --no-pager'
ssh dlgrv 'readlink /var/www/book.dlgrv.com/current; readlink /opt/htlb-api/htlb-api; systemctl is-active htlb-api.service'
curl -fsS https://book.dlgrv.com/en/ -o /dev/null
curl -fsS https://api.dlgrv.com/api/htlb/v1/health
```

Compare the book release SHA and delivery journal with `main` and the successful GitHub run. Check that API health returns `ok: true`, the book loads and legacy chapter URLs resolve. Verify the GitHub Pages redirect after changes to the redirect site.

## Failure and rollback

- For a failed build, fix the cause in a PR. For expired artifacts, re-run the **whole** current `main` push workflow so both artifacts have the same attempt number.
- Before manual recovery, stop `htlb-delivery.timer` and wait for `htlb-delivery.service` to finish. Do not interrupt a switch or start a second worker. Check the journal and active links. Prefer a revert PR for a bad published release.
- For the book, verify the previous release's `index.html` and atomically restore its `current` link as `deployer`. Verify HTTPS.
- For the API, roll back **only the binary** and check health. Never overwrite live `pb_data` with a pre-release snapshot: guest sessions, bookmarks and account changes might have been written since. If the old binary cannot read the new schema, preserve all data and backups and follow the private recovery guide before taking further action.
- Resume the timer only after reconciling the running release with `main`; otherwise polling can reapply the bad revision.

## Backup policy

Pre-release snapshots are not off-host backups. Schedule nightly PocketBase backups (`CreateBackup` or an offline copy of all `pb_data`, including WAL), encrypt them, keep an off-host copy and drill restores quarterly in isolation.
