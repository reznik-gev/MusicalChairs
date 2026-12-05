# Releasing Musical Chairs

How a version of Musical Chairs becomes a published release that customers install. The decision behind it is [0102](../decisions/0102-2026-10-19-release-workflow.md). Versions are MAJOR.MINOR.PATCH ([0063](../decisions/0063-2026-10-08-release-versioning.md)), tagged on `main`, or on `release/X.Y` for hotfixes ([0064](../decisions/0064-2026-10-08-branching-workflow.md)).

## Between releases: keep the changelog
A PR that changes something users or operators notice adds a line under `## [Unreleased]` in [`CHANGELOG.md`](../../CHANGELOG.md), in the same PR.
- Write it for the person using or running Musical Chairs: what they can do now, or what changed for them. "Find where someone sits from the top bar", not "Add the search endpoint".
- Group lines under **For everyone**, **For admins** and **For operators**. Leave out internal changes: tests, refactors, CI.
- English only. These notes are for operators, not text in the app.

## Cutting a release
1. **Pick the version** with 0063's rules: MAJOR for breaking changes, MINOR for features, PATCH for fixes only.
2. **Open a release PR** that renames `## [Unreleased]` to `## [X.Y.Z] - YYYY-MM-DD`, and adds a new empty `## [Unreleased]` above it. Merge it once CI passes. The version number itself comes from the tag (0063), so no file needs it. It's written into the bundle, not into the images: each part of Musical Chairs reads it from the installation's `.env` when it starts ([0161](../decisions/0161-2026-12-05-a-release-is-its-candidate-promoted.md)).
   - **In the same PR, record the user guide's GIFs again** ([0147](../decisions/0147-2026-11-17-the-guides-gifs-are-recorded-again-before-each-release.md)): bring up the Northwind demo, freshly seeded and showing the new version ([0156](../decisions/0156-2026-11-27-the-guides-gifs-show-the-version-being-released.md): `MUSICAL_CHAIRS_VERSION=X.Y.Z uv run python ../deploy/demo/demo.py switch --main`, from `backend/`), and run `pnpm guide:gifs` in `frontend/` (it needs ffmpeg). Look at each of the twelve GIFs, in English and in Hebrew, and commit them. Nothing checks this step yet, so don't skip it.
3. **Tag the merged commit and push the tag:**
   ```bash
   git switch main && git pull
   git tag -a vX.Y.Z -m "Musical Chairs X.Y.Z"
   git push origin vX.Y.Z
   ```
   Only admins can create `v*` tags (a tag ruleset).
4. **Watch the release workflow** (Actions → release). It checks the tag and the changelog, builds the images (or, for `vX.Y.Z`, promotes its candidate: see [Promoting a candidate](#promoting-a-candidate)), assembles `musical-chairs-X.Y.Z.tar.gz`, and lists the known vulnerabilities in its images and packages ([0128](../decisions/0128-2026-11-08-vulnerability-scanning.md)). Then it installs it on a clean runner. There it runs the scripted check and the Playwright browser tests. In parallel, the **upgrade test** installs the last published release (not a pre-release), upgrades it to this one with `musical-chairs upgrade`, checks it, rolls back with `musical-chairs rollback` and checks again ([0107](../decisions/0107-2026-10-21-operator-cli.md)). Until a release exists, it's skipped with a notice. This takes about 20–30 minutes.
5. **Check the run together, before approving** ([0157](../decisions/0157-2026-11-27-what-to-do-about-1-0-0s-scan-findings.md)). The workflow waits at the `release` environment. A Claude Code session reads the run and reports:
   - each job's result, and which checks and browser tests actually ran;
   - the version, whether it's a pre-release, and the notes;
   - every vulnerability finding, compared with the accepted ones in [0129](../decisions/0129-2026-11-08-first-scan-findings.md), 0157 and the records that refine them, such as [0160](../decisions/0160-2026-12-04-what-to-do-about-1-0-0-rc-3s-scan-findings.md). The findings only warn, so nothing stops a release that has them. The session brings only what's new or newly fixable, each with a recommendation.

   The owner decides to fix or accept each of those. Accepted ones are written into a record. A fix goes in a PR, and then a new release candidate.
6. **Try the bundle by hand, before approving** (the owner; [0160](../decisions/0160-2026-12-04-what-to-do-about-1-0-0-rc-3s-scan-findings.md)), for the first release candidate of a release that changes how Musical Chairs is installed, 1.0.0 included. Download the bundle and its `.sha256` from the waiting run (`gh run download <run> -n bundle`). On a clean Linux host, check the `.sha256`, then follow the bundle's `docs/install.md` as an operator would. Sign in, look at the version in the sidebar, open the user guide, take a backup and restore it. Try Active Directory sign-in if you can: the runner can't. If it finds a bug, reject the run (**Review deployments → Reject**) and fix it in a new release candidate.
7. **Approve the publish step** (the owner): **Review deployments → Approve**. The repository is public, so the release is public from then on. Only then does the GitHub Release appear, with the bundle, its `.sha256` file and the changelog entry as its notes. The session checks the Release page: title, pre-release mark, notes and both files.

**Who does what:** a session prepares the release PR, reads each run and checks the published release. Only the owner approves the release PR and says when it merges, pushes the tags, decides on findings and approves the publish step.

### Release candidates
Tag `vX.Y.Z-rc.N` to try a version before releasing it. It goes through the same steps, and is published as a **pre-release** with the notes of `## [X.Y.Z]`. So the release PR comes first, as for a final release. A candidate gets fixes only, never features ([0159](../decisions/0159-2026-12-02-what-the-1-0-0-rc-2-hand-test-changes.md)). If a candidate needs a fix, merge it in a PR and tag the new commit `vX.Y.Z-rc.N+1`. The dropped candidate's run is still waiting at the `release` environment: the owner rejects it (**Review deployments → Reject**), so it can't be published by mistake later. When a candidate is good and published, tag its commit `vX.Y.Z`: the release is that candidate, promoted (below). Pre-releases never count as "the last published release" for the upgrade test.

### Promoting a candidate
A release is its tested candidate, promoted: the same images, byte for byte, in a new wrapper ([0161](../decisions/0161-2026-12-05-a-release-is-its-candidate-promoted.md)). When `vX.Y.Z` is pushed, the workflow looks for a published `vX.Y.Z-rc.N` pre-release on the same commit, the highest `N` if there are several. Then:
- It **builds nothing**. `deploy/promote.sh` downloads the candidate's bundle and `.sha256` from its GitHub Release, checks them, loads its images and tags Musical Chairs' own `X.Y.Z`. PostGIS is copied from the candidate's bundle, never pulled again.
- Only the **wrapper** changes: the file name, `VERSION`, `compose/.env.example`, `README.md` and the release notes. The notes come from `## [X.Y.Z]`, as the candidate's did.
- It **proves the images are the same**: each image's ID in the new bundle must equal the candidate's, and the run's summary lists both. The ID is the hash of the image's settings and every layer. The image files differ only in the tag written inside them, so their lines in `SHA256SUMS` change.
- **Everything else runs as for any release:** the scans, the bundle test and browser tests on the promoted bundle, the upgrade test, the session's read of the run (step 5) and the owner's approval (step 7). The hand test (step 6) isn't repeated: the images are the ones tried.

The images' version label says `X.Y.Z` without `-rc.N`, in the candidate too, so `docker inspect` reads right after a promotion. If `X.Y.Z` has no published candidate, as for a quick hotfix, the workflow builds the images as before. If it has candidates but none on the tagged commit, the run fails (below).

To promote by hand, after `deploy/build-images.sh` and `deploy/bundle.sh` made a candidate:
```bash
deploy/promote.sh dist/musical-chairs-1.2.0-rc.1.tar.gz 1.2.0 /tmp/notes.md dist
```

### Hotfixes for an older version
Create `release/X.Y` from the `vX.Y.Z` tag, if it doesn't exist yet. Cherry-pick the fix from `main`, add its `## [X.Y.Z+1]` entry to that branch's `CHANGELOG.md`, and tag `vX.Y.Z+1` there. The workflow accepts tags on `release/X.Y` branches whose `X.Y` matches the tag.

## When something fails
- **"isn't a release tag"** or **"on neither main nor release/X.Y"**: delete the tag (`git push origin :vX.Y.Z`; it was never published), fix it, and tag again.
- **"no '## [X.Y.Z]' section"**: the release PR is missing or was named differently. Fix `CHANGELOG.md` in a PR, then move the tag to the new commit.
- **"has published candidates (…), but none is on this commit"**: `vX.Y.Z` isn't on the good candidate's commit. Delete the tag and tag the candidate's commit. A release that must differ from every candidate needs a new candidate first.
- **"the images of musical-chairs-X.Y.Z.tar.gz aren't vX.Y.Z-rc.N's"**: the promotion didn't reuse the candidate's images. The run's summary shows which image differs. Nothing was published; don't approve it, and look at `deploy/promote.sh`.
- **The upgrade test fails:** the new release can't upgrade an installation of the last one, or roll it back. Its job shows where, with the stack's logs. Nothing was published.
- **The bundle test fails:** the run shows the failing check, the stack's logs and the Playwright traces (the `playwright-traces` artifact). Nothing was published. Fix it, then release a new commit.
- **A dry run** builds and tests without publishing: Actions → release → **Run workflow**, on any branch. It builds the images as a candidate, `0.0.0-dryrun.N-rc.1`, promotes it to `0.0.0-dryrun.N` and tests the promoted bundle, so promoting is tried every time (0161). It uses the `## [Unreleased]` notes, or a placeholder line while that section is empty, as it is right after a release PR ([0157](../decisions/0157-2026-11-27-what-to-do-about-1-0-0s-scan-findings.md)). PRs that change the release workflow or its scripts run one on their own.

## Trying a bundle by hand
```bash
deploy/build-images.sh 1.2.0-rc.0
deploy/release-notes.sh --not-a-release Unreleased > /tmp/notes.md
deploy/bundle.sh 1.2.0-rc.0 /tmp/notes.md dist
deploy/promote.sh dist/musical-chairs-1.2.0-rc.0.tar.gz 1.2.0 /tmp/notes.md dist   # optional
deploy/test-bundle.sh dist/musical-chairs-1.2.0-rc.0.tar.gz     # Linux only; KEEP=1 leaves it running
```
