# 6. Release process

How a new build goes from source to users, and the checks that stop the wrong thing being
published. Only the maintainer of the repository and of the project page publishes; this chapter
is for them and for anyone preparing a release for review.

## 6.1 What a release is

A release is three things that must agree with each other:

1. **The sources** in `firmware/` (and `hsm_bin.py`, `theme.py`, the boot GIF), which, with
   Hotone's official V2.2, produce one exact file.
2. **`patcher.html`**, which produces the same exact file in a browser.
3. **The documents** that state the file's SHA-256 and describe what it does.

Identity is the **SHA-256** of `HSM_AMPERO_MINI_v1.0.bin`. So far every build has kept the
version name `1.0` (the `VERSION` file drives the boot animation text, the About string and the
file name), so the hash, not the name, says *which* v1.0 you have. Current:
`e9151fff5d83114e4ee8d9a737b56c2767afbe2aff06e18fb2cb5f8e7dce97e3`. Decide with the owner
whether a new feature round gets a new version number.

## 6.2 The path of a change, step by step

1. **Work on a copy** of `firmware/` (the repository's own copy is the release source).
2. **Edit** `hsm.s`, `hsm.c`, `scenes.c`, `theme.py`, `build.py` (see [docs/02](02-build-system.md)).
3. `python3 firmware/assemble.py` → `hsm_bin.py`; `python3 firmware/build.py <official>` → the
   `.bin` and its SHA-256.
4. **Verify** ([docs/05](05-testing-and-emulator.md), run from `tools/emulator/`): structure, LEDs,
   features, theme, fields, scenes, navigation, BPM, pedals, and the screens (`screens.py`).
5. **Show the screens first.** Before a tester flashes anything, send them the emulator pictures
   of every screen that changed (use clear sample names, for example `MS800` and `HSM CLEAN`) and
   wait for approval, because flashing erases user presets.
6. **Give the tester a test build** under a distinct file name, with a short guide: what changed,
   what to try, what to look and listen for (LED flicker, audio clicks…), how to go back.
7. **Iterate** until the tester approves it on the pedal. Settings that people tune by feel (the
   pulse depth took four rounds of numbers) should live in one table or constant.
8. **Freeze.** The approved `.bin` is the release. Record its SHA-256.
9. **Documents.** Update `README.md` (what users see, hash table, testing status),
   `CHANGES.md` (every change against V2.2), `TECHNICAL.md` (addresses, storage), `HISTORY.md`
   (a new numbered section with the hash) and, if the design changed, `docs/`.
10. **Pictures.** Redraw the affected pictures in `images/screens/` from the final `.bin`. Check
    which of the other pictures are unchanged (compare the files); do not re-upload pictures that
    did not change. Remember that they are emulator renders.
11. **`patcher.html`**: `python3 tools/make_patcher.py <official>`. Then test it for real, both
    with Hotone's `.zip` and with the `.bin` inside: both must save a file whose SHA-256 is the
    release hash (it can be run headless, for example in Node with a small DOM stub).
12. **Clean-room check of the repository folder** (next section).
13. **Commit** with a plain one-line message in imperative English that says what changed,
    for example `HSM STUDIO v1.0 final: SCENE SWITCH, SCENE TAP, FS2 HOLD, LED colours and ACTIVE LED`.
    No attribution lines, no automatic suggestions pasted in.
14. **Verify the commit**: for every public file, fetch it from `raw.githubusercontent.com` at
    the commit and compare its SHA-256 with the local file. They must all match.
15. **The project page** (hsmdesign.tech/studio) embeds the same builder and repeats the hash
    and the feature list: the owner updates its text and uploads the new page plugin. A
    contributor does not need to do this.

## 6.3 What must never be in the repository

Check the folder you are about to publish for each of these:

| Never | How to check |
|---|---|
| Any firmware: `.bin`, Hotone's `.zip`, `.prst`, editor files | `find . -iname '*.bin' -o -iname '*.zip' -o -iname '*.prst'` prints nothing |
| Code or data from another community mod | review of `git diff`; `hsm_bin.py` is built only from our three sources |
| Personal data: names, e-mails, absolute local paths, tokens, `.env` files | `grep -rIn '/Users/\|@\|token\|\.env' .` and read what it finds |
| Build debris | no `__pycache__`, `.DS_Store`, temporary files |
| Wrong claims about hardware | the "Testing status" in the README says what was and was not confirmed |

The file `patcher.html` is allowed because it holds only the bytes that differ from the official
file (all ours) plus two hashes; check that it is not larger than expected (about 100 KB).

## 6.4 How files reach GitHub

Any normal git workflow works for contributors (a fork and a pull request). The maintainer's own
flow, which has some constraints: the repository belongs to an account that is separate from the
machine where the work is done, so uploads are done through the web page (**Add file ›
Upload files**) by dragging only the *changed* files into it, choosing **commit directly to
`main`**, typing the plain message, and then running the byte-for-byte verification of step 14.
The upload keeps each file's folder, so drag the folders `firmware/`, `docs/`, `images/`… as they
are. Delete a file with the web editor if a release removes one.

## 6.5 Rolling back

If a release has a problem:

* Users: flash Hotone's official V2.2 again (README › Going back). Set the **global EQ to OFF
  first** if it was on ([lessons](07-lessons-and-pitfalls.md#the-global-eq-and-the-ctrl-states)).
* Repository: revert to the previous commit's files and rebuild `patcher.html`; keep a copy of
  the previous release folder before every release so that this takes minutes.
* Say so in `HISTORY.md`; never silently replace a build under the same hash.

## 6.6 Checklist

```
[ ] sources assembled, build.py output has the expected SHA-256 (and only that)
[ ] suites pass on that exact file (docs/05); screens looked at; tester approved
[ ] README, CHANGES, TECHNICAL, HISTORY updated; hash tables updated; testing status honest
[ ] images regenerated only where pixels changed
[ ] patcher.html rebuilt and tested with the .zip and the .bin
[ ] no firmware files, no personal data, no debris in the folder
[ ] plain commit message
[ ] every public file verified by SHA-256 against the commit
[ ] project page updated by the owner
```
