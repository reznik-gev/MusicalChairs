# 0161 — A release is its tested candidate, promoted: same images, new wrapper

- **Date:** 2026-12-05
- **Status:** Accepted
- **Refines:** [0063](0063-2026-10-08-release-versioning.md) (the version is set when the app starts, not when it's built), [0097](0097-2026-10-18-production-images.md) (no version inside the images; the version label), [0102](0102-2026-10-19-release-workflow.md) (a final release's run promotes its candidate instead of building), [0104](0104-2026-10-21-v1-release-scope-and-support.md) (where the web app reads its version)
- **Relates to:** [0157](0157-2026-11-27-what-to-do-about-1-0-0s-scan-findings.md) and [0160](0160-2026-12-04-what-to-do-about-1-0-0-rc-3s-scan-findings.md) (who checks a run, and the hand test before publishing), [0159](0159-2026-12-02-what-the-1-0-0-rc-2-hand-test-changes.md) (a candidate gets fixes only)

## Context
The owner hand-tests a release candidate's bundle before its publish step is approved ([0160](0160-2026-12-04-what-to-do-about-1-0-0-rc-3s-scan-findings.md)). When the candidate is good, `vX.Y.Z` is tagged on its commit, and the release workflow builds every image again. A rebuild installs Debian's and Red Hat's newest packages ([0129](0129-2026-11-08-first-scan-findings.md)) and pulls PostGIS again, so the release isn't the bytes the owner tried. The owner wants the release to be the tested candidate, promoted.

That isn't possible today, because the version is built into everything:
- `deploy/build-images.sh` passes it as a build argument. The API, web and backup images keep it in `ENV`, and every image in its `org.opencontainers.image.version` label.
- The web app has it compiled in (`VITE_MUSICAL_CHAIRS_VERSION`) for the sidebar and the user menu ([0104](0104-2026-10-21-v1-release-scope-and-support.md)).
- The images are tagged `musical-chairs-*:<version>`, and the bundle's file name, `VERSION` and `.env` name it. Compose picks the images by that tag.

This is work after 1.0.0 ([0159](0159-2026-12-02-what-the-1-0-0-rc-2-hand-test-changes.md)): 1.0.0 itself is released the old way.

## Options considered
How the web app learns the version:
- **nginx serves it** ✅: `musical-chairs-web` answers `GET /version.json` from its own environment, as its `/healthz` already does. It's the version of the app on the screen, as 0104 chose, and it still shows while the API is down.
- The API tells it, in `/api/v1/auth/me` or a new endpoint. Only signed-in users would learn the version, and the real version shows in `pnpm dev`. But it's the backend's version: during a rolling update or in a tab left open across an upgrade, it can name a version the page isn't running, and it vanishes while the API is down.
- nginx writes it into `index.html` at start. No extra request, but `index.html` is pre-compressed and the Content Security Policy forbids inline scripts: the most moving parts.

What the images' version label says:
- **`X.Y.Z` without the `-rc.N`** ✅: rc.3's images say `1.0.0`, the release they're a candidate for, so the promoted release reads right in `docker inspect`.
- No version label; the revision (the git commit) and the creation time stay.
- The version the images were built as: a promoted `1.0.0` would say `1.0.0-rc.3`.

How a promotion starts:
- **Tag `vX.Y.Z`, and the workflow promotes a candidate if there is one** ✅ (details in the decision).
- Always need a candidate: a hotfix would need an rc tag and a run first, about 30 more minutes.
- A separate "Run workflow" with the candidate as input: two ways to make a release, and a plain tag still rebuilds.

What a promotion run checks:
- **Everything but the build** ✅: the scans, the bundle test and browser tests on the repacked bundle, the upgrade test, and the session's read of the run before the owner's approval.
- The scans and the bundle test's scripted check only: the release's own upgrade path wouldn't be tried.
- Only the proof that the images are the same: nothing would run the repacked bundle, and new findings would show only in the next release.

Where the candidate's images come from:
- **Its published GitHub Release** ✅: always there, and the file the publish step uploaded from the run the owner tried.
- Its run's `bundle` artifact: the very bytes tried, but artifacts expire after 7 days.

## Decision
1. **The version is read when each part starts, from `MUSICAL_CHAIRS_VERSION` in the installation's `.env`.** Compose passes it to the API, the migrate job, `musical-chairs-web` and the backup service. No image holds it in `ENV` or in its compiled code. *(Claude's choice, the owner approved the approach)*
2. **The web app reads its version from `GET /version.json`, served by `musical-chairs-web`'s nginx:** `{"version":"1.2.0"}`. *(The owner's choice)*
   - It answers without sign-in, with `Cache-Control: no-cache`. Anyone could already read the version in the public JavaScript, so nothing new is revealed. *(Claude's choice)*
   - `musical-chairs-web` refuses to start when the version has characters other than letters, digits, `.`, `+` and `-`, so the setting can't break its config. Run alone, without compose, it reads `0.0.0-dev`. *(Claude's choice)*
   - In `pnpm dev`, Vite answers `/version.json` from the `MUSICAL_CHAIRS_VERSION` it starts with, or `0.0.0-dev`. The demo and the guide's GIFs ([0156](0156-2026-11-27-the-guides-gifs-show-the-version-being-released.md)) keep working as they do. *(Claude's choice)*
   - The sidebar and the user menu show no version until the answer comes, and none if it fails, rather than a wrong one. *(Claude's choice)*
3. **Every image's `org.opencontainers.image.version` label is `X.Y.Z`, without `-rc.N`.** A dry run's images say `0.0.0`. The revision and creation-time labels stay. *(The owner's choice)*
4. **Tagging `vX.Y.Z` promotes its candidate.** *(The owner's choice)*
   - If a published (not draft) `vX.Y.Z-rc.N` pre-release is on the same commit, the run promotes it. If several are, the highest `N`. *(The owner's choice; highest N is Claude's)*
   - If `X.Y.Z` has published candidates but none on this commit, the run fails: the tag is probably on the wrong commit.
   - If `X.Y.Z` has no published candidate, such as a quick hotfix, the run builds the images, as today.
5. **A promotion downloads the candidate's bundle and `.sha256` from its GitHub Release**, checks the `.sha256` and the bundle's `SHA256SUMS`, loads its images and tags Musical Chairs' images `X.Y.Z`. PostGIS comes from the candidate's bundle too, never pulled again: its image file is copied as it is. *(The owner's choice)*
6. **The run proves the images are the same.** It compares each image's ID in the new bundle with the candidate's. The ID is the hash of the image's configuration, which names the hash of every layer. It fails on any difference, and lists both in the run's summary. The image files themselves differ only in the tag written inside them, so their lines in `SHA256SUMS` change. *(The owner's choice)*
7. **Only the wrapper changes:** the file name, `VERSION`, `compose/.env.example`, `README.md` and the release notes, made from `CHANGELOG.md`'s `## [X.Y.Z]` at the same commit, as the candidate's were. *(The owner's choice)*
8. **A promotion run checks everything but the build:** the image and package scans, the bundle test and browser tests on the promoted bundle, the upgrade test, and the session's read of the run before the owner approves the publish step ([0157](0157-2026-11-27-what-to-do-about-1-0-0s-scan-findings.md) point 3). The hand test isn't repeated. A new finding is handled as for any run: accepted in a record, or fixed in a new candidate. *(The owner's choice)*
9. **Every dry run promotes too.** It builds `0.0.0-dryrun.N-rc.1`, promotes it to `0.0.0-dryrun.N` with the same script, and tests the promoted bundle. The bundle test checks that the API and `/version.json` report the bundle's `VERSION`, and that every Musical Chairs image's label is `0.0.0`. So each PR that changes the release machinery shows the version comes from when the app starts. *(Claude's choice)*
10. **`deploy/promote.sh <candidate.tar.gz> <version> <notes> [out-dir]`** does the promotion, and refuses a version that isn't the candidate's without its `-rc.N`. `deploy/bundle.sh` learns `--images-from <dir>`, which copies third-party image files from a candidate's `images/` instead of pulling them. *(Claude's choice)*

## Consequences
- `backend/Dockerfile`, `deploy/web/Dockerfile` and `deploy/backup/Dockerfile` lose the version in `ENV`. `deploy/build-images.sh` passes only `X.Y.Z` for the label. `frontend/vite.config.ts` stops compiling the version in. `deploy/compose/compose.yml` passes `MUSICAL_CHAIRS_VERSION` to the API, migrate and web services.
- `.github/workflows/release.yml` finds the candidate, promotes or builds, and writes the image IDs into the run's summary. `deploy/promote.sh` is new. `deploy/test-bundle.sh` checks `/version.json` and the labels.
- The [releasing guide](../guides/releasing.md) says how to promote. Its "Trying a bundle by hand" shows `deploy/promote.sh`.
- The first release that can be promoted is the first one whose candidate is built after this change: 1.0.1 or 1.1.0. `v1.0.0` is built as before.
- An installation upgraded from 1.0.0 gets the version from its new `compose.yml`, which the new bundle brings. Its rollback goes back to 1.0.0's `compose.yml` and images, which still have it built in.
- Operators who run `docker inspect` see `X.Y.Z` in the version label of a candidate's images too.
