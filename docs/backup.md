# Backup and restore

State lives in the `/data` volume (`stovie-data` in `compose.yaml`):

- `stovie.db` (SQLite, WAL mode, plus `-wal`/`-shm` files while running)
- `media/` (recipe images and the kept import sources: photos, PDFs, their rendered pages and pasted texts)

Do not copy `stovie.db` with a plain `cp` while the app runs: you can get a torn copy.

## Option 1: online backup (no downtime)

Needs the `sqlite3` CLI on the host.

```sh
docker run --rm -v stovie_stovie-data:/data -v "$PWD:/backup" alpine \
  sh -c 'apk add -q sqlite && sqlite3 /data/stovie.db ".backup /backup/stovie.db" && cp -r /data/media /backup/media'
```

(The volume is named `<project>_stovie-data`; check with `docker volume ls`.)

## Option 2: stop, copy, start

```sh
docker compose stop
docker run --rm -v stovie_stovie-data:/data -v "$PWD:/backup" alpine tar czf /backup/stovie-data.tgz -C /data .
docker compose start
```

## Recipe export (ZIP)

In the app, export all recipes as a ZIP of schema.org JSON-LD files. This is portable and readable anywhere, but it does not contain users, sessions or version history. Use it in addition to, not instead of, a data backup.

## Restore

Stop the container, replace `stovie.db` and `media/` in the volume with the backup (delete any `stovie.db-wal` and `stovie.db-shm`), start the container. The same `APP_SECRET_KEY` is needed to read the stored Bring! passwords; with another one, users connect Bring! again. Sessions stay valid.
