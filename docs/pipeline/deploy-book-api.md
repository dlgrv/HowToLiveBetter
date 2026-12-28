# Deploy: book.dlgrv.com + api.dlgrv.com

Ops checklist for the interactive book stack (fork dlgrv). Product decisions live in [interactive-site-ideas.md](interactive-site-ideas.md).

## Hosts

| Host | Role |
|------|------|
| `https://book.dlgrv.com` | Static book (nginx → `/var/www/book.dlgrv.com`) |
| `https://book.dlgrv.com/login/` | Sign-in page (Google/GitHub); `?next=` returns to the book URL after OAuth |
| `https://api.dlgrv.com` | `htlb-api` (Go + PocketBase) behind nginx → `127.0.0.1:8090` |
| `https://dlgrv.github.io/HowToLiveBetter/` | Permanent redirect → `book.dlgrv.com` (deep links preserved via 404.html JS) |

DNS (Cloudflare, grey cloud / DNS only): `book` and `api` A → dlgrv `178.104.217.93`.

SSH host alias: `dlgrv` (see `~/.ssh/config`).

Nginx vhosts and TLS certificates for `book.dlgrv.com` and `api.dlgrv.com` are owned by `dlgrv/dlgrv-infra` (private): `stacks/nginx/`, `hosts/vps/`. This repo keeps no copies.

## Repo layout

- [`api/`](../../api/) — Go module (`htlb-api`), custom routes `/api/htlb/v1`
- [`deploy/`](../../deploy/) — systemd unit, deploy scripts, THIRD_PARTY
- Book: [`deploy/book/`](../../deploy/book/) on the VPS. API: `deploy-api.yml`; PR checks: `ci.yml` and `ebooks.yml`.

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

## API secrets (GitHub Environment `production`)

- `DEPLOY_SSH_KEY`, `DEPLOY_HOST`, `DEPLOY_USER`
- Never commit OAuth client secrets or encryption keys

## Book releases

`htlb-book-ci.timer` polls the public `main` ref two minutes after each run. A matching SHA in the active release name skips the build. GitHub Actions checks pull requests on hosted runners with read-only repository access. No PR event or artifact reaches the VPS. The private runner pool, API deployment and ebook publishing are independent.

The installed controller starts Docker and drops privileges for Git and publication. The build uses a full single-branch clone, a pinned local image, UID 65042, no network, no secrets and no production mounts. It runs tests, lint, link and content checks, then stages the site. `deployer` checks the output, sitemap, history, remote SHA and current release before replacing `current` atomically. IndexNow is best effort. The five newest automatic releases and the previous release are retained; legacy directories are not pruned.

### Install or update

Use a reviewed checkout of merged `main`. Never run host scripts out of the build checkout. Reserve UID/GID 65042 for this container and the anonymous Git clone. The host needs Docker, systemd, Git, Python 3.11+, curl and util-linux. The existing `current` symlink must point to a timestamped directory in `releases/` under the book docroot. Stop the timer and wait for any running build before replacing the controller. Reinstall after reviewing changes to the controller, image dependencies, or IndexNow helper; normal content and site changes need no intervention.

```bash
git archive HEAD deploy/book deploy/scripts/indexnow.py | ssh dlgrv '
  set -eu
  install -d -m 0755 /opt/htlb-book-ci
  cd /opt/htlb-book-ci
  tar --no-same-owner -xf -
  docker build -t htlb-book-ci:1 deploy/book
  docker image inspect htlb-book-ci:1 --format "{{.Id}}" > image.id
  install -m 0644 deploy/book/htlb-book-ci.* /etc/systemd/system/
  systemctl daemon-reload
  systemctl enable --now htlb-book-ci.timer'
ssh dlgrv 'systemctl list-timers htlb-book-ci.timer; journalctl -u htlb-book-ci.service -n 25; readlink /var/www/book.dlgrv.com/current'
```

Compare the active SHA with `git ls-remote origin refs/heads/main` and verify the public site. A failed check leaves the old site live; the next poll retries. For emergency manual publication, stop the timer, wait for the service to finish, then use `make pages-artifact` and `deploy/scripts/deploy-book.sh` with the deployer's SSH credentials. Restarting the timer restores `main`.

## Manual API deployment

Use `deployer` + `~/.ssh/htlb_deployer` → `178.104.217.93`. Book docroot is writable by `deployer`. API: `deployer` has NOPASSWD `systemctl` / `ln` / `chown` / `tar`; after each API release keep `/opt/htlb-api` as `root:htlb` `755` and `pb_data` as `htlb:htlb` (otherwise systemd fails with `status=200/CHDIR`).

```bash
# ssh/rsync as deployer with the deploy key
WRAP=$(mktemp -d)
printf '%s\n' '#!/bin/bash' 'exec /usr/bin/ssh -i "$HOME/.ssh/htlb_deployer" -o IdentitiesOnly=yes -o BatchMode=yes "$@"' >"$WRAP/ssh"
chmod +x "$WRAP/ssh"
export PATH="$WRAP:$PATH" RSYNC_RSH="$WRAP/ssh"
export DEPLOY_USER=deployer DEPLOY_HOST=178.104.217.93

make api-build
bash deploy/scripts/deploy-api.sh
```

## Deploy order (API)

1. `go test` / lint green  
2. `CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build`  
3. Backup `pb_data` on server  
4. Rsync binary → `/opt/htlb-api/htlb-api`  
5. `systemctl restart htlb-api`  
6. Smoke: `GET /api/htlb/v1/health`, guest session, 401 on bookmarks without token  
7. On failure: restore previous binary + restart  

## Rollback (book)

Stop `htlb-book-ci.timer` and wait for `htlb-book-ci.service` to finish. Read the previous release name from the `Published` journal entry. As `deployer` in `/var/www/book.dlgrv.com`, set `previous` to that name, verify `releases/$previous/index.html`, then run `ln -s "$PWD/releases/$previous" current.rollback && mv -Tf current.rollback current`. Verify HTTPS. Keep the timer stopped until the fix or revert is merged; then start it again.

## Backup

Nightly: `htlb-api` `CreateBackup` or copy `pb_data` (include WAL); encrypt (`age`); off-host copy; restore drill quarterly.

## Cutover checklist (2026-10)

Live:

- `https://book.dlgrv.com/en/` — static book
- `https://api.dlgrv.com/api/htlb/v1/health` — API
- Guest: `POST /guest/session`, `X-HTLB-Sync` on `/bookmarks`
- GitHub Pages serves the redirect only

Still manual:

- GitHub Environment `production` secrets: `DEPLOY_SSH_KEY`, `DEPLOY_HOST`, `DEPLOY_USER=deploy`
- OAuth Google + GitHub client IDs/secrets in `/etc/htlb-api.env`, then `systemctl restart htlb-api`
- PocketBase first superuser: `ssh dlgrv` → `/opt/htlb-api/htlb-api superuser upsert EMAIL PASS` (admin UI `/_/` — public shell, auth-gated)
- Confirm github.io serves the redirect to `book.dlgrv.com` (deep links preserved) after next Pages deploy on `main`
