# Review brief for task 001
You are read-only: Read, Grep, Glob and git diff / log / show only; no edits, no build, no verify.
Base commit: aae9b4af29dea8826a238d0e7a730d911cd725f9 (git diff aae9b4af29dea8826a238d0e7a730d911cd725f9...HEAD).
Do not write any file. Return the whole review as your final message, first line exactly `Review: PASS` or `Review: FAIL`; the watcher saves it as Docs/Reports/review-001.md.
Owner-only criteria (spec text starting `Owner:` or `Evidence: owner`, audit level open) are OPEN for the owner's eyes: never a FAIL reason, also not when the report has no proof for them. A criterion asking for a screenshot or HTML dump passes when the file exists.

## Audit (scripted, no model; input, not the verdict)
| Level | Kind | Finding | Why |
|---|---|---|---|
| soft | scope | docs/Reports/jobbase-001.txt changed outside the spec's scope | new file outside the folders where new files are fine |
## Diff stat
```
 desktop/App.axaml                                  | 157 ++++++++++++++++++---
 desktop/App.axaml.cs                               |   2 +
 desktop/Converters/StatusBrushConverter.cs         |  33 +----
 desktop/ViewModels/MainViewModel.cs                |  33 +++++
 desktop/Views/ChatView.axaml                       |  39 +++--
 desktop/Views/MainWindow.axaml                     |  10 +-
 desktop/Views/MemoryView.axaml                     |  42 ++++--
 desktop/Views/MemoryView.axaml.cs                  |   9 +-
 desktop/Views/QueueView.axaml                      |  75 +++++++---
 docs/Reports/001.md                                |  47 ++++++
 docs/Reports/jobbase-001.txt                       |   1 +
 ...001-light-and-dark-themes-for-the-desktop-cl.md |  65 +++++++++
 tests/test_desktop_theme.py                        | 156 ++++++++++++++++++++
 13 files changed, 566 insertions(+), 103 deletions(-)
```

## Spec
```
# Task 001: Light and dark themes for the desktop client

Status: todo   Depends on: none   Model: sonnet   Turns: 60

## Goal
The Avalonia desktop client gets two themes. The current look becomes the **Dark** theme with unchanged colours, and a new **Light** theme is added. A switch in the left sidebar changes the theme at once, without a restart.

Assumptions:
- "Context menu on left side" means the left navigation sidebar in `desktop/Views/MainWindow.axaml`, not a right-click menu or the per-chat `···` menu.
- The switch is a `ToggleSwitch` labelled "Light theme", placed at the bottom of the sidebar above the "local only" note. Off means Dark.
- The choice is remembered between runs. Dark is the default. Following the operating system theme is not part of this task.

## Scope
- `desktop/App.axaml`
  - Add `ResourceDictionary.ThemeDictionaries` with `Dark` and `Light` dictionaries that define the same set of colour or brush keys.
  - Replace the colour literals in the styles with `{DynamicResource ...}`.
  - Keep `RequestedThemeVariant="Dark"` as the default.
- `desktop/Views/MainWindow.axaml`: add the switch and replace the colour literals.
- `desktop/Views/ChatView.axaml`, `desktop/Views/MemoryView.axaml`, `desktop/Views/QueueView.axaml`: replace the colour literals.
- `desktop/Views/MemoryView.axaml.cs`: the brushes created in code (citation numbers, passage text, highlighted words, best-match card) must use the theme resources. They must also update if the theme changes while the content is shown.
- `desktop/Converters/StatusBrushConverter.cs`: the status, tint, lamp and chat bubble colours must come from the theme and update on a switch. A converter does not run again just because the theme changed, so replace the colour converters with style classes or another theme-aware binding. `BubbleSide` can stay.
- `desktop/ViewModels/MainViewModel.cs`: add the theme state. On change, set `Application.Current.RequestedThemeVariant` and save the choice.
- `desktop/App.axaml.cs`: apply the saved choice at startup.
- Save the choice (`Dark` or `Light`) in a per-user settings file, `theme.txt` (new). It is created at runtime, not committed to the repository, and lives in the `specdesk-desk` folder under `ApplicationData`, where the pinned chats are already saved. Handle file errors as the pins code in `desktop/ViewModels/ChatViewModel.cs` does: a missing, unreadable or invalid file means Dark, and a failed write does not crash the app.
- `tests/test_desktop_theme.py` (new)

Light palette:
- Use light surfaces (window, sidebar, cards, inputs), dark text and the same indigo accent `#6366F1`.
- Darken the status and highlight colours (green, red, amber, grey, indigo text) so they stay readable on light surfaces.
- The user chat bubble stays indigo with light text. The answer bubble is light with dark text, so the two need separate text colours.

## Do not touch
- `specdesk/`, including `specdesk/static/index.html`
- `panel/`
- `desktop/Services/`, `desktop/Models/`
- `desktop/SpecdeskDesk.csproj` (no new packages)
- `.github/workflows/ci.yml`, `spec-forge.json`, `spec-forge-session.json`
- Layout, spacing, fonts and animations of the existing UI

## Acceptance criteria
1. `desktop/App.axaml` defines `Dark` and `Light` theme dictionaries with identical, non-empty sets of keys.
2. Every colour used by the current UI keeps its exact value in the `Dark` dictionary.
3. No `.axaml` file under `desktop/` has a hex or named colour outside the theme dictionaries. `Transparent` and the colour inside `BoxShadow` are allowed.
4. No `.cs` file under `desktop/` has a hex colour literal or calls `Color.Parse`.
5. Every theme resource key referenced from `.axaml` or `.cs` files is defined in both dictionaries.
6. In the `Light` dictionary, each text colour has a contrast ratio of at least 4.5:1 against every surface it is drawn on. This includes status text on cards, and the text of both chat bubbles.
7. `desktop/Views/MainWindow.axaml` has a `ToggleSwitch` in the sidebar, labelled "Light theme" and bound to a theme property of `MainViewModel`.
8. The theme property sets `RequestedThemeVariant` to `Light` or `Dark` and writes the value to the settings file described in Scope. Startup reads that file and falls back to Dark.
9. `dotnet build desktop -c Release` succeeds with no new warnings.
10. `uv run pytest` passes.

## Tests
Add `tests/test_desktop_theme.py` (new), using only the Python standard library. It reads the desktop sources as text or XML and covers:
- criteria 1 and 3 to 7;
- criterion 2, with an expected table of the current dark values taken from the sources before editing;
- criterion 8, as a source check for the property, the settings file name and the startup read, since the repository has no .NET test project.

For criterion 6, list the text and surface key pairs explicitly in the test and compute the WCAG contrast ratio.

Run `uv run pytest` and `dotnet build desktop -c Release`.

Manual check, to be reported as not done if no display is available:
- Switch the theme on the Queue, Spec chat and Memory pages, with an open source window and existing chat bubbles. Everything changes at once.
- Restart the app. The choice is kept.
- In Light, check hover, selected and disabled states and the flyout menus.

```

## Report
```
Status: NEEDS-EYES
Verdict: NEEDS-EYES
Timing: build 218s, verify 1s

| N | criterion | test |
|---|-----------|------|
| 1 | Dark and Light dictionaries with identical, non-empty keys | `test_both_themes_define_the_same_keys` (not run) |
| 2 | Dark keeps the exact current values | `test_dark_values_are_unchanged` (not run); values copied from the sources before editing |
| 3 | No colour in `.axaml` outside the dictionaries | `test_no_colour_outside_the_theme_dictionaries` (not run); a search of `Views/*.axaml` for hex values finds only the `BoxShadow` colour and the `&#183;` entity |
| 4 | No hex literal or `Color.Parse` in `.cs` | `test_no_colour_in_code` (not run); a search finds none |
| 5 | Referenced keys exist in both dictionaries | `test_referenced_keys_exist_in_both_themes` (not run) |
| 6 | Light text contrast at least 4.5:1 | `test_light_text_is_readable` (not run); only the tightest pairs were estimated by hand |
| 7 | "Light theme" `ToggleSwitch` in the sidebar, bound to `MainViewModel` | `test_sidebar_has_the_theme_switch` (not run) |
| 8 | Theme is applied, saved and read at startup | `test_theme_is_applied_saved_and_restored` (not run) |
| 9 | Release build with no new warnings | `dotnet build desktop -c Release`: succeeded, 0 warnings, 0 errors |
| 10 | `uv run pytest` passes | not run: the command is not allowed in this session |

## Changed files
- `desktop/App.axaml`
- `desktop/App.axaml.cs`
- `desktop/Views/MainWindow.axaml`
- `desktop/Views/ChatView.axaml`
- `desktop/Views/MemoryView.axaml`
- `desktop/Views/MemoryView.axaml.cs`
- `desktop/Views/QueueView.axaml`
- `desktop/Converters/StatusBrushConverter.cs`
- `desktop/ViewModels/MainViewModel.cs`
- `tests/test_desktop_theme.py` (new)
- `Docs/Reports/001.md` (this report)

## Test result
- `dotnet build desktop -c Release`: passed, 0 warnings.
- `uv run pytest`: not run.

## Decisions to check
- White text on `#6366F1` is 4.47:1, below criterion 6. In Light only, accent buttons are filled `#4F46E5` (hover `#4338CA`). Borders and progress bars keep `#6366F1`. Dark is unchanged.
- Colours built in code and the status, lamp and bubble colours now use style classes, so they follow a theme switch.

## Left to do
- Run `uv run pytest`.
- Manual check, **not done** (the app was not started):
  - Switch the theme on Queue, Spec chat and Memory, with an open source window and existing chat bubbles.
  - Check that citation numbers and highlighted words are coloured in both themes.
  - Restart and check that the choice is kept.
  - In Light, check hover, selected and disabled states and the flyout menus. In particular, check the text on a hovered accent button and a hovered "Delete" item, whose colours may come from the Fluent theme.
  - Compare Dark with the old look.
Stats: build 218s, verify 1s

```
