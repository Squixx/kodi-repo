# kodi-repo

A Kodi repository with patched builds of [Jellyfin for Kodi](https://github.com/jellyfin/jellyfin-kodi).

Every day (and on every push) CI clones upstream `master`, applies the patches in
[`patches/jellyfin-kodi/`](patches/jellyfin-kodi), runs the upstream test suite, builds
the addon and publishes the repository to <https://squixx.github.io/kodi-repo/>. If a
patch stops applying the run fails and nothing is published.

GitHub switches off scheduled workflows after 60 days without a commit. The
`keepalive` job pushes an empty commit once the repository has been quiet for 50
days, so the daily build keeps running.

## Patches

| Patch | Why |
|---|---|
| `0001` poll the sync queue, advance the watermark only from it | New items were missed whenever the websocket went silent, and `LastIncrementalSync` advanced past them on the next unrelated update, so only a full resync recovered them. Runs `fast_sync` every 10 minutes and commits the watermark only after a fast sync's updates are written. |
| `0002` share the fast sync enabled check | Refactor from review: one `fast_sync_enabled()` helper for both callers. |
| `0003` keep the watermark when a writer fails | From review: if any writer in a batch fails, the watermark stays put so the next poll retries those items. |

All three are the commits of [jellyfin/jellyfin-kodi#1261](https://github.com/jellyfin/jellyfin-kodi/pull/1261), rebased on upstream `master`.

## Versioning

`<upstream version>.<upstream commit count>.<REVISION>`, e.g. `2.2.0.5222.1+py3`. It rises
with every upstream commit, stays above the official build of the same upstream
version, and `patches/jellyfin-kodi/REVISION` must be bumped whenever a patch changes
without upstream moving — otherwise Kodi sees the same version and won't update.

## Install in Kodi

1. Settings → System → Add-ons → enable **Unknown sources**.
2. Settings → File manager → Add source → `https://squixx.github.io/kodi-repo/`, name it `kiwinode`.
3. Add-ons → Install from zip file → `kiwinode` → `repository.kiwinode-1.0.0.zip`.
4. Add-ons → My add-ons → Video add-ons → Jellyfin → **Versions** → pick the version from
   *Kiwinode repository*. Kodi then takes updates for Jellyfin from this repository.

## Updating a patch

Rebase the PR branch (`fix/library-sync-watermark` on the jellyfin-kodi fork) on upstream `master`, then:

```sh
git -C ../jellyfin-kodi format-patch upstream/master..fix/library-sync-watermark -o "$PWD/patches/jellyfin-kodi"
```

Delete the old `.patch` files first, and bump `REVISION`.
