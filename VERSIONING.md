# Release numbers

Every release that goes live (a push or merge to `main`, which GitHub Pages serves) gets a number
**MAJOR.MINOR.PATCH**, starting at **9.0.0** (2026-12-17). Builds before that were stamped
`2026-12-08.N` (the last was 2026-12-08.122).

| part | when | example |
|---|---|---|
| MAJOR | a milestone: a new body system or layer (muscles, organs, vessels…), a big redesign | 9.4.2 → 10.0.0 |
| MINOR | something new: a feature, a view or region, a batch of landmarks or questions | 9.4.2 → 9.5.0 |
| PATCH | a fix: a bug, wording, a name or fact correction, speed | 9.4.2 → 9.4.3 |

A release is one bump, whatever the number of PRs in it; when in doubt between two, take the higher.

## How to bump

Never edit the number by hand. From the repository root:

```
node tools/bump_version.mjs patch     # or minor, major, or an exact X.Y.Z (only upward)
node tools/bump_version.mjs --check   # the files agree (run before publishing)
node tools/bump_version.mjs --show    # the current number
```

It writes `index.html` (`<meta name="app-version">`, every `?v=` cache-busting reference and the
old-style `<meta name="skull-version">` stamp) and `VERSION` in `test.html`.

Several threads release at once: merge the newest `origin/main` into your branch first, then bump,
and right before merging check your number is still above `main`'s. If two releases collide on the
same number, the later one bumps again.

## Where it shows

- The foot of the Display menu: "Phiên bản 9.0.0" / "Version 9.0.0".
- The developer read-out (`?dev=1`) and the device test page.

## Updating installed apps

`js/update_check.js` reads `app-version` from the live `index.html` and loads a newer release by
itself (at start and on return to the app, never during a note page, review or exam). A release
number is newer than every old `2026-12-08.N` stamp. iPads still on a build from before 9.0.0 read
only `skull-version`, so the bump helper keeps writing it as `2026-12-09.<number>` (9.1.2 →
2026-12-09.9001002), which is always newer than their own; after that one update they read
`app-version`. Do not remove that meta.
