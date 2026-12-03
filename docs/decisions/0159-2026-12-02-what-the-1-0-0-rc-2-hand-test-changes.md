# 0159 — What the 1.0.0-rc.2 hand test changes

- **Date:** 2026-12-02
- **Status:** Accepted
- **Refines:** [0107](0107-2026-10-21-operator-cli.md) (how `musical-chairs install` creates the first admin), [0157](0157-2026-11-27-what-to-do-about-1-0-0s-scan-findings.md) (who checks a release before it's published)

## Context
The owner installed `v1.0.0-rc.2`'s bundle by hand, as an operator would ([0157](0157-2026-11-27-what-to-do-about-1-0-0s-scan-findings.md) point 4). The bundle came from the release run, which was waiting at the publish step. The host modelled a client's: a new Hyper-V VM with Ubuntu 24.04.5 Desktop, Docker Engine 29.10.1 and Compose 5.8.1, then cut off from the internet. The install, the user guide, editing a floor, people and seats, a backup and a restore all worked. These came up:

1. **The first admin needed a last name.** `musical-chairs install` asks for the admin's name and suggests the start of their email, here `admin`. It splits the name at the first space, so a one-word name leaves the last name empty. Keycloak requires one, so it asked for it at the first sign-in.
2. **The admin could sign in only with their email.** The installer makes the email the username too, but its question says only "The first admin's email". The owner tried a short name first.
3. **`musical-chairs backup restore`** fails with `musical-chairs backup now | musical-chairs backup list`. It doesn't point to `musical-chairs restore`, which the owner then found in `--help`.
4. **Editor keys read the letter typed, not the key pressed.** While looking into item 5, Claude found that the floor editor matches `KeyboardEvent.key`. With a Hebrew keyboard, R types `ר`, so rotating, the tool letters (V, W, …), and Ctrl+Z, C and V do nothing.
5. **R reloaded the page instead of rotating a desk.** Not a Musical Chairs bug: the owner's Brave has the Vimium extension, whose `r` reloads the page before the page sees the key. Excluding the site in Vimium fixed it.
6. **The backups folder's owner shows as `dnsmasq`.** The backup service runs as uid 999, which Ubuntu Desktop gives to `dnsmasq`. Not a bug: the folder is closed to other users, and install.md already says the backup service's user is 999.
7. **The owner's QA notes** asked for features: **Add Building** and **Add Floor** buttons beside the "…" menus, like **Add Site**; the highest floor listed on top; a way to mark stairs, elevators and corridors on a plan; and links from the locations in the free seats search to their site, building and floor.

rc.2's waiting run had nowhere written down for what to do with it once the candidate is dropped.

## Options considered
For items 1 and 2:
- **Ask only for the email; the username and first name come from it; the realm doesn't require a last name** ✅
- Ask for the first and last name separately: no realm change, but two questions where one email says enough.
- Keep one name question, with no suggested answer, and ask again until it has two words: the smallest change, but still a question the owner didn't want.
- Leave it, and say in install.md that Keycloak asks once.

For what goes into the next candidate:
- **Only fixes; the QA features come after 1.0.0** ✅. A release candidate that grows features needs another full round of testing, and isn't the release it was meant to try.
- The small features (the buttons, the floor order, the links) in rc.3 too.

For item 1's scope within that:
- **All of the installer change in rc.3** ✅: the owner sees the email-only admin as the fix.
- Only stop the one-word name (no realm change), the rest after 1.0.0.

## Decision
1. **rc.2 isn't published.** The fixes below go into `v1.0.0-rc.3`, which goes through the same steps, the hand test included. *(The owner's choice)*
2. **A release candidate gets fixes only, never features.** The four QA features (item 7) wait until after 1.0.0. *(The owner's choice)*
3. **`musical-chairs install` asks only for the first admin's email.** *(The owner's choice)*
   - The **username** is the part before `@`, in lower case: `Dana.Levi@example.com` signs in as `dana.levi`. Signing in with the email works too, as it does today. *(The owner's choice; lower case is Claude's choice, since Keycloak stores usernames in lower case anyway)*
   - When that part is shorter than 3 characters, or has characters other than letters, digits, `.`, `_` and `-`, Keycloak may refuse it as a username or a first name. The username is then the whole email, and the first name is `admin`. *(Claude's choice)*
   - The **first name** is that username. There's **no last name**. *(The owner's choice)*
   - `--admin-name` goes. A scripted install that still passes it fails with a message that says the name now comes from the email. Nothing published has the flag yet: rc.1 and rc.2 are pre-releases. *(Claude's choice)*
   - The installer's last line names both: "Sign in as `dana.levi` or `Dana.Levi@example.com`". *(Claude's choice)*
4. **The `musical-chairs` realm doesn't require a last name**, for anyone: the realm file sets Keycloak's user profile with `lastName` optional. The first name stays required. *(The owner's choice, the first name is Claude's)*
   - **No upgrade step changes existing realms.** Keycloak imports the realm file only when the realm doesn't exist yet, so an upgrade wouldn't carry the change. But nothing published has the old realm: pre-releases don't count for upgrades ([the releasing guide](../guides/releasing.md#release-candidates)). A later realm change will need an upgrade step, and the record that makes it decides how. *(Claude's choice)*
5. **Editor letter keys work with a Hebrew keyboard.** A key that types a Latin letter still means that letter, so AZERTY's letters keep their meaning. When a letter key (`KeyboardEvent.code` `KeyA` to `KeyZ`) types anything else, like `ר` or `'`, it means the Latin letter of that key, here R or W. On a Latin layout, the same happens to punctuation on a letter key, such as AZERTY's `,` on the M key; no shortcut uses those letters today. `?`, the digits of a typed measurement and the named keys (Escape, Enter, the arrows) don't change. *(Claude's choice: a bug fix)*
6. **`musical-chairs backup` with anything but `now` or `list`** says, as it fails, that restoring is `musical-chairs restore <backup>`. *(Claude's choice: a bug fix)*
7. **A dropped candidate's waiting run is rejected** by the owner (**Review deployments → Reject**), so it can't be published by mistake later. The releasing guide says so. *(Claude's choice)*
8. **Items 5 and 6 change nothing.** *(The owner's choice for item 5)*

## Consequences
- `deploy/bin/musical-chairs`, its `--help` and install.md change for the first admin. The bundle test installs a first admin from an email and checks their username, first name and missing last name. The restore drill, which creates users of its own, doesn't change.
- `deploy/keycloak/musical-chairs-realm.json` gets the user profile. The bundle test checks that a user without a last name signs in with no extra step.
- `frontend/src/editor/useEditorKeys.ts` maps anything but a Latin letter, typed on a letter key, to that key's letter. Tests cover a Hebrew keyboard.
- The releasing guide's release candidate section says what to do with a dropped candidate.
- The QA features of item 7 are kept here until after 1.0.0. Each is then decided with the owner in a record of its own.
