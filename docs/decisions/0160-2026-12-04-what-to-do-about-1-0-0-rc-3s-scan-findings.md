# 0160 — What to do about 1.0.0-rc.3's scan findings

- **Date:** 2026-12-04
- **Status:** Accepted
- **Refines:** [0157](0157-2026-11-27-what-to-do-about-1-0-0s-scan-findings.md) (1.0.0's scan findings, and when the hand test happens)
- **Relates to:** [0129](0129-2026-11-08-first-scan-findings.md) (findings with no fix yet), [0159](0159-2026-12-02-what-the-1-0-0-rc-2-hand-test-changes.md) (rc.3, and candidates get fixes only)

## Context
`v1.0.0-rc.3`'s release run ([47228767697](https://github.com/reznik-gev/MusicalChairs/actions/runs/47228767697)) passed every job and waited at the publish step. Claude read it as [0157](0157-2026-11-27-what-to-do-about-1-0-0s-scan-findings.md) point 3 says, and compared each High and Critical finding with rc.2's run ([46176945037](https://github.com/reznik-gev/MusicalChairs/actions/runs/46176945037)). Our own Python and frontend packages still have none. The counts of High and Critical findings per image:

| Image | rc.2 | rc.3 |
|---|---|---|
| `musical-chairs-api` | 53 | 53 |
| `musical-chairs-backup` | 56 | 56 |
| `musical-chairs-keycloak` | 6 | 5 |
| `musical-chairs-web` | 72 | 71 |
| `postgis/postgis:18-3.7` | 123 | 128 |

What changed:
- **Newly fixable:** three High findings in `sqlite-libs` in `musical-chairs-keycloak` (CVE-2026-119373, CVE-2026-119379 and CVE-2026-119586). Red Hat fixed them in `3.34.1-12.el9_9`, but Keycloak's `26.8` image, which ours is built on, doesn't have that yet. `sqlite-libs` is part of the image's operating system. Musical Chairs' Keycloak keeps its data in PostgreSQL. A fourth one, CVE-2026-119374, is gone.
- **New, with no fix yet:** `libexpat1` (CVE-2026-137992) in `musical-chairs-web` and PostGIS, and `libmariadb3` with `mariadb-common` (CVE-2026-101679, CVE-2026-101775 and CVE-2026-101796) in PostGIS. Debian findings with no fix are what [0129](0129-2026-11-08-first-scan-findings.md) accepts.
- **Gone:** `libtiff6` (CVE-2026-36849) and `libxml2` (CVE-2026-86139), from `musical-chairs-web` and PostGIS.
- **Not new:** Guava's CVE-2026-102554 is 0157's, and its fixed version now reads `33.7.2-android`. PostGIS's other fixable findings are gosu's Go standard library and `zstd`, which 0157 accepted.

The review of this record found that the hand test's order wasn't written down. [0157](0157-2026-11-27-what-to-do-about-1-0-0s-scan-findings.md) point 4 and the releasing guide say the owner tries a candidate by hand **after** it's published. In practice the owner tried rc.2's bundle from its run while it waited at the publish step ([0159](0159-2026-12-02-what-the-1-0-0-rc-2-hand-test-changes.md)), and rc.3 is tried the same way.

## Options considered
For the `sqlite-libs` findings:
- **Accept them until Keycloak's image has the fix** ✅. `musical-chairs-keycloak` follows the `26.8` tag, so the fix comes with the first build after Keycloak publishes an image with it.
- Patch Keycloak's image ourselves: install Red Hat's fixed package into it in a build stage. Our Keycloak would then differ from the one Keycloak tested, and the fix means a new candidate, rc.4, with another hand test, for a library Musical Chairs' Keycloak doesn't use for its data.

For when the hand test happens:
- **Before the publish step is approved, on the bundle from the waiting run** ✅. A candidate that fails it is never made public: it's rejected, as [0159](0159-2026-12-02-what-the-1-0-0-rc-2-hand-test-changes.md) says for a dropped candidate.
- After publishing, as 0157 wrote it: the bundle tried is the published one, byte for byte, but a candidate that fails is already public.

## Decision
1. **The three `sqlite-libs` findings in `musical-chairs-keycloak` are accepted** until Keycloak's image has the fix. rc.3 goes on to its hand test as it is. *(The owner's choice)*
2. **The new Debian findings with no fix**, `libexpat1` and `libmariadb3` with `mariadb-common`, fall under [0129](0129-2026-11-08-first-scan-findings.md)'s acceptance, and weren't brought to the owner as choices. *(Claude's choice: 0129 accepts every Debian finding with no fix yet, and PostGIS's MariaDB client libraries by name, so these aren't new in the sense of 0157 point 3)*
3. **The owner's hand test comes before the publish step is approved.** It's done on the bundle from the run waiting at the publish step, with its `.sha256` file (`gh run download <run> -n bundle`), with the same steps as [0157](0157-2026-11-27-what-to-do-about-1-0-0s-scan-findings.md) point 4. If it finds a bug, the owner rejects the run, and the fix goes into the next candidate. Otherwise the owner approves the publish step, and the session checks the GitHub Release as before. This replaces 0157 point 4's "after it's published". *(The owner's choice)*

## Consequences
- The [releasing guide](../guides/releasing.md) has the hand test as step 6, before approving the publish step, now step 7.
- The [releasing guide](../guides/releasing.md) compares a run's findings with 0129, 0157 and the records that refine them, so this record's acceptance holds for the next run too.
- No code changes. The `v1.0.0-rc.3` run's publish step waits for the owner's hand test, then the owner's approval.
- **Look again** when a release's scan shows `sqlite-libs` fixed in `musical-chairs-keycloak`, and when `libexpat1` or `libmariadb3` get a fix.
