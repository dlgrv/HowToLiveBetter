#!/bin/bash
set -euo pipefail
umask 022
work=/run/htlb-book-ci
exec 9>"$work/lock"
flock -n 9 || exit 0
clean=(env -i PATH=/usr/bin:/bin HOME=/nonexistent GIT_TERMINAL_PROMPT=0)
publisher=(setpriv --reuid=deployer --regid=deployer --clear-groups "${clean[@]}" python3 -B -m deploy.book.publish)
plan=$("${publisher[@]}" plan)
[[ -n $plan ]] || exit 0
read -r sha previous remote <<< "$plan"
image=$(<image.id)
[[ $image =~ ^sha256:[a-f0-9]{64}$ && $sha =~ ^[a-f0-9]{40}$ ]]
echo "Building main $sha with $image"
install -d -m 0755 -o 65042 -g 65042 "$work/source" "$work/output"
setpriv --reuid=65042 --regid=65042 --clear-groups "${clean[@]}" git clone \
  --quiet --bare --no-tags --single-branch --branch main "$remote" "$work/source"
docker run --rm --pull=never --name htlb-book-ci --network none --read-only \
  --user 65042:65042 --cap-drop ALL --security-opt no-new-privileges \
  --cpus=2 --memory=2g --pids-limit=256 --tmpfs /tmp:rw,exec,nosuid,nodev,size=1g,mode=1777 \
  --mount "type=bind,src=$work/source,dst=/source,readonly" \
  --mount "type=bind,src=$work/output,dst=/output" "$image" "$sha"
"${publisher[@]}" "$work/output" "$sha" "$previous"
