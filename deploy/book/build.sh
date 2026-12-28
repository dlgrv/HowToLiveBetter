set -euo pipefail
git clone --quiet --no-hardlinks --single-branch --branch main /source /tmp/book
cd /tmp/book
test "$(git rev-parse HEAD)" = "$1"
test "$(git rev-parse --is-shallow-repository)" = false
ln -s /opt/venv .venv
make test test-integration lint check-links check-content pages-artifact
cp -R .publish/. /output/
