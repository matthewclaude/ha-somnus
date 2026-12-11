# Report: README covers the Marketplace (HA 2026.11+) as well as HACS

**Verdict: DONE** — all gate checks passed, three changes applied, all checks passed.

## Gate

1. `git --no-optional-locks status` (before changes) — no modified tracked files: PASS

```
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
```

2. `git rev-parse HEAD origin/main` — match: PASS

```
1e5136f429cfa9cd82734c4494292a00614b28dc
1e5136f429cfa9cd82734c4494292a00614b28dc
```

3. Exactly one `## Install with HACS` line (line 29); section ran lines 29–36, up to `## Add the integration` at line 37: PASS

```
29:## Install with HACS
37:## Add the integration
```

4. Exactly one line starting `2. To remove the code as well, open **HACS**` (line 249), inside `## Remove the integration` (line 244): PASS

```
249:2. To remove the code as well, open **HACS**, find **Somnus**, open its
244:## Remove the integration
```

5. `grep -n 'install-with-hacs' README.md docs/*.md` — no output, exit 1. No anchor links found, so none were updated: PASS

## README.md diff

```diff
diff --git a/README.md b/README.md
index 42ddd1c..0f596db 100644
--- a/README.md
+++ b/README.md
@@ -26,7 +26,19 @@ used.
    Sides**. You will need to choose the same thing in Home Assistant, because
    the pad does not report it.
 
-## Install with HACS
+## Install from the Marketplace
+
+Home Assistant 2026.11 and later has HACS built in as the **Marketplace**. On
+older versions, install HACS first and follow the HACS steps.
+
+### Marketplace — Home Assistant 2026.11 and later
+
+1. Go to **Settings → Marketplace** and choose **Add from link**.
+2. Paste `https://github.com/matthewclaude/ha-somnus` and choose **Add**.
+3. Find **Somnus** in the Marketplace and install it.
+4. Restart Home Assistant.
+
+### HACS — Home Assistant 2026.10 and earlier
 
 1. In Home Assistant open **HACS**, then the three-dot menu, then **Custom
    repositories**.
@@ -246,8 +258,9 @@ Somnus Lab), not from Home Assistant.
 1. Go to **Settings → Devices & services** and open **Somnus**. Open the
    three-dot menu next to the pad and choose **Delete**. This removes the
    device, its entities and any "Can't reach the Somnus pad" notice.
-2. To remove the code as well, open **HACS**, find **Somnus**, open its
-   three-dot menu and choose **Remove**. Then restart Home Assistant.
+2. To remove the code as well, open the Marketplace (or HACS on Home Assistant
+   2026.10 and earlier), find **Somnus**, open its three-dot menu and choose
+   **Uninstall** (**Remove** in HACS). Then restart Home Assistant.
 
 Removing the integration changes nothing on the pad: it keeps running at its
 last setting. Automations, scripts and dashboard cards that used its entities
```

## CHANGELOG.md diff

```diff
diff --git a/CHANGELOG.md b/CHANGELOG.md
index 63ea56b..dd0d890 100644
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@ -21,6 +21,8 @@ All notable changes to this project are documented here. The format follows
   Entity IDs are unchanged.
 - HACS validation now runs every check, including brands (the icon in the
   integration's brand folder).
+- README: install and removal steps now cover the Marketplace (Home Assistant
+  2026.11 and later) as well as HACS.
 
 ## [0.1.2] - 2026-12-10
 
```

## Checks

### Replaced blocks compared with the specified text

Each block was taken from README.md and compared with `diff` against the text in the task. Both were identical (no diff output). One blank line is kept before `## Add the integration`.

```
CHANGE1 IDENTICAL
CHANGE2 IDENTICAL
```

### Heading list (`grep -n '^## \|^### ' README.md`)

```
14:## Before you start
29:## Install from the Marketplace
34:### Marketplace — Home Assistant 2026.11 and later
41:### HACS — Home Assistant 2026.10 and earlier
49:## Add the integration
71:## What you get
103:### One Bed vs Dual Sides
125:## Automation examples
138:### Get the bed ready at bedtime
159:### Turn the pad off in the morning
172:### Tell me when the water is low
193:### Tell me when the pad reports an error
208:## Repairs notice
218:## Diagnostics
224:## Known limits
256:## Remove the integration
270:## License
```

The order matches what the task expects.

### Tests (`.venv/bin/python -m pytest`)

```
============================= test session starts ==============================
platform darwin -- Python 3.12.13, pytest-8.3.4, pluggy-1.7.0
rootdir: /Users/matthew/Projects/ha-somnus
configfile: pyproject.toml
testpaths: tests
plugins: asyncio-0.24.0, cov-6.0.0, github-actions-annotate-failures-0.2.0, pytest_freezer-0.4.8, sugar-1.0.0, socket-0.7.0, picked-0.5.0, aiohttp-1.0.5, syrupy-4.8.0, anyio-4.16.0, timeout-2.3.1, unordered-0.6.1, xdist-3.6.1, requests-mock-1.12.1, homeassistant-custom-component-0.13.205
asyncio: mode=Mode.AUTO, default_loop_scope=function
collected 59 items

tests/test_binary_sensor_diagnostics.py ...                              [  5%]
tests/test_climate.py .......................                            [ 44%]
tests/test_config_flow.py .........                                      [ 59%]
tests/test_coordinator.py ......                                         [ 69%]
tests/test_icons.py ....                                                 [ 76%]
tests/test_repairs.py ........                                           [ 89%]
tests/test_sensor.py ......                                              [100%]

============================== 59 passed in 1.49s ==============================
exit 0
```

### `git diff --stat`

```
 CHANGELOG.md |  2 ++
 README.md    | 19 ++++++++++++++++---
 2 files changed, 18 insertions(+), 3 deletions(-)
```

### `git --no-optional-locks status --short` and HEAD

```
 M CHANGELOG.md
 M README.md
?? docs/REPORT-readme-marketplace.md
HEAD: 1e5136f429cfa9cd82734c4494292a00614b28dc
```

(This report, docs/REPORT-readme-marketplace.md, is new and untracked once written. It does not appear in the status output above because the output was captured before the report was written.)

Deviations: none.

## What cannot be checked locally

- How GitHub renders the README: the new `###` subheadings, the em dashes in their text, and the auto-generated anchor `#install-from-the-marketplace`.
- How the Home Assistant Marketplace (and HACS on older versions) shows the README on the integration page.
- Whether the Marketplace screens match the wording: **Settings → Marketplace**, **Add from link**, **Add**, **Uninstall**. These steps were copied from the task as given and not tried on a live Home Assistant 2026.11+ instance.
