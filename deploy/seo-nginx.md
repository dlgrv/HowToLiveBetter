# Serve Markdown on book.dlgrv.com

The JavaScript reader and AI clients fetch raw `.md` files. Do not redirect them to HTML. The existing `location /` falls back to `/index.html`, which can turn a missing chapter into a `200` response.

In `dlgrv-infra`, save the current `hosts/vps/etc/nginx/sites-available/book.dlgrv.com.conf`. Add this sibling of `location /` inside the **HTTPS** server, leaving the existing root, `/llms.txt` and HTML routes unchanged:

```nginx
location ~* \.md$ {
    types { text/markdown md; }
    charset utf-8;
    charset_types text/markdown;
    try_files $uri =404;
}
```

Keep the MIME mapping local to this block. Do not use `add_header` here: it can suppress the inherited `Strict-Transport-Security` and `Link` headers.

## Apply and check

After installing the edited vhost, run `sudo nginx -t && sudo systemctl reload nginx`. Check without following redirects:

```sh
base=https://book.dlgrv.com
for path in README.md book/en/01-Do-Not-Die-Early.md book/en/__missing__.md en/; do
    printf '\n/%s\n' "$path"
    curl -sS -D - -o /dev/null "$base/$path"
done
```

Expect `200` and `Content-Type: text/markdown; charset=utf-8` for both existing files, `404` for the missing file, and `200` with `text/html` for `/en/`. Confirm `Strict-Transport-Security` and the `Link` to `/llms.txt` remain present, including on the 404.

**Rollback:** Restore the saved vhost, repeat the same test and reload command, then verify the original responses. No book rebuild is needed.
