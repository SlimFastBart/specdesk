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
