"""Source checks for the desktop client's themes (there is no .NET test project)."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

DESKTOP = Path(__file__).resolve().parents[1] / "desktop"
UI = "{https://github.com/avaloniaui}"
X_KEY = "{http://schemas.microsoft.com/winfx/2006/xaml}Key"
BRUSH_PROPERTIES = {"Background", "Foreground", "BorderBrush", "Fill", "Stroke", "Color"}

# the colours of the UI before the Light theme was added
DARK = {
    "WindowBrush": "#0A0F1E", "SidebarBrush": "#0D1426", "CardBrush": "#121A2F",
    "CardBorderBrush": "#1E2A47", "DividerBrush": "#1A2440", "OutlineBrush": "#2A3566",
    "InputBrush": "#0D1427", "InputBorderBrush": "#24304F", "ButtonBrush": "#1B2540",
    "ButtonHoverBrush": "#26335A", "SelectedBrush": "#232E57", "ListHoverBrush": "#18223D",
    "ChipBrush": "#1A2440", "RowHoverBrush": "#172041", "ActiveBrush": "#1D2850",
    "RaisedBrush": "#16203D", "DropTargetBrush": "#141C38", "MatchBrush": "#1B2450",
    "CitationBadgeBrush": "#312E81", "WhereBadgeBrush": "#1F2B57", "BackdropBrush": "#CC050810",
    "ScrollThumbBrush": "#3B4A78", "AccentBrush": "#6366F1", "AccentButtonBrush": "#6366F1",
    "AccentHoverBrush": "#7C7FF5", "OnAccentBrush": "White", "HeadingBrush": "#F1F4FB",
    "TextBrush": "#E6EAF5", "SoftTextBrush": "#C7D0EA", "DetailTextBrush": "#B6C0DA",
    "LabelBrush": "#7C88A8", "MutedBrush": "#8B95B0", "FaintBrush": "#9AA6C4",
    "IndigoTextBrush": "#A5B4FC", "CitationBadgeTextBrush": "#C7D2FE",
    "ModalShadow": "0 18 60 0 #99000000",  # added with the Card control; the shadow of dialogs
    "UserBubbleBrush": "#4F46E5", "UserBubbleTextBrush": "#F1F5F9",
    "AnswerBubbleBrush": "#1A2440", "AnswerBubbleTextBrush": "#F1F5F9",
    "SuccessBrush": "#4ADE80", "DangerBrush": "#F87171", "NeutralBrush": "#94A3B8",
    "WarningBrush": "#FBBF24", "SuccessTintBrush": "#224ADE80", "DangerTintBrush": "#22F87171",
    "NeutralTintBrush": "#2294A3B8", "WarningTintBrush": "#22FBBF24",
}

# text key -> surfaces it is drawn on ("Name+Name" is a tint over a surface)
PAGE = ["WindowBrush", "CardBrush"]
TEXT_ON = {
    "HeadingBrush": PAGE + ["SidebarBrush"],
    "TextBrush": PAGE + ["SidebarBrush", "InputBrush", "ButtonBrush", "ButtonHoverBrush", "SelectedBrush",
                         "ListHoverBrush", "RowHoverBrush", "ActiveBrush", "RaisedBrush"],
    "SoftTextBrush": ["CardBrush", "MatchBrush"],
    "DetailTextBrush": ["CardBrush"],
    "LabelBrush": PAGE + ["ChipBrush", "InputBrush"],
    "MutedBrush": PAGE + ["SidebarBrush", "InputBrush", "RaisedBrush", "ActiveBrush", "RowHoverBrush",
                          "SelectedBrush", "ListHoverBrush", "ButtonHoverBrush"],
    "FaintBrush": ["CardBrush", "InputBrush", "RaisedBrush", "OutlineBrush"],
    "IndigoTextBrush": ["CardBrush", "MatchBrush", "WhereBadgeBrush"],
    "CitationBadgeTextBrush": ["CitationBadgeBrush"],
    "OnAccentBrush": ["AccentButtonBrush", "AccentHoverBrush"],
    "UserBubbleTextBrush": ["UserBubbleBrush"],
    "AnswerBubbleTextBrush": ["AnswerBubbleBrush"],
    "SuccessBrush": ["CardBrush", "SuccessTintBrush+RaisedBrush", "SuccessTintBrush+ActiveBrush"],
    "DangerBrush": ["CardBrush", "DangerTintBrush+RaisedBrush", "DangerTintBrush+ActiveBrush"],
    "NeutralBrush": ["CardBrush", "NeutralTintBrush+RaisedBrush", "NeutralTintBrush+ActiveBrush"],
    "WarningBrush": ["CardBrush", "MatchBrush", "WarningTintBrush+RaisedBrush", "WarningTintBrush+ActiveBrush"],
}


def themes():
    root = ET.parse(DESKTOP / "App.axaml").getroot()
    holder = root.find(f".//{UI}ResourceDictionary.ThemeDictionaries")
    return {d.get(X_KEY): {b.get(X_KEY): b.text.strip() for b in d} for d in holder}


def sources(pattern):
    return [p for p in DESKTOP.rglob(pattern) if not {"bin", "obj"} & set(p.relative_to(DESKTOP).parts)]


def read(relative):
    return (DESKTOP / relative).read_text(encoding="utf-8-sig")


def test_both_themes_define_the_same_keys():
    t = themes()
    assert set(t) == {"Dark", "Light"}
    assert t["Dark"] and set(t["Dark"]) == set(t["Light"])


def test_dark_values_are_unchanged():
    assert themes()["Dark"] == DARK


def test_no_colour_outside_the_theme_dictionaries():
    for path in sources("*.axaml"):
        text = path.read_text(encoding="utf-8-sig")
        text = re.sub(r"<ResourceDictionary\.ThemeDictionaries>.*</ResourceDictionary\.ThemeDictionaries>",
                      "", text, flags=re.S)
        text = re.sub(r'BoxShadow="[^"]*"', "", text)
        assert not re.search(r"(?<!&)#[0-9A-Fa-f]{3,8}\b", text), path  # &#183; is an entity
        for element in ET.fromstring(text).iter():
            assert element.tag not in (f"{UI}SolidColorBrush", f"{UI}Color"), path
            values = [(k, v) for k, v in element.attrib.items() if k in BRUSH_PROPERTIES]
            if element.get("Property") in BRUSH_PROPERTIES:
                values.append((element.get("Property"), element.get("Value", "")))
            for name, value in values:
                assert value == "Transparent" or value.startswith("{"), f"{path}: {name}={value}"


def test_no_colour_in_code():
    for path in sources("*.cs"):
        text = path.read_text(encoding="utf-8-sig")
        assert "Color.Parse" not in text, path
        assert not re.search(r'"#[0-9A-Fa-f]{3,8}"', text), path


def test_referenced_keys_exist_in_both_themes():
    used = set()
    for path in sources("*.axaml") + sources("*.cs"):
        text = path.read_text(encoding="utf-8-sig")
        used |= set(re.findall(r"\{DynamicResource (\w+)\}", text))
        used |= set(re.findall(r'Resource\w*\(\s*"(\w+)"', text))
    assert used
    for name, keys in themes().items():
        assert used <= set(keys), (name, used - set(keys))


def rgba(value):
    if value == "White":
        return 255, 255, 255, 1.0
    digits = value[1:]
    alpha = int(digits[:2], 16) / 255 if len(digits) == 8 else 1.0
    return (*(int(digits[-6:][i:i + 2], 16) for i in (0, 2, 4)), alpha)


def luminance(rgb):
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (v / 255 for v in rgb)]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def test_light_text_is_readable():
    light = themes()["Light"]
    for text, surfaces in TEXT_ON.items():
        for surface in surfaces:
            *top, alpha = rgba(light[surface.split("+")[0]])
            if "+" in surface:
                under = rgba(light[surface.split("+")[1]])[:3]
                top = [alpha * a + (1 - alpha) * b for a, b in zip(top, under)]
            low, high = sorted((luminance(rgba(light[text])[:3]), luminance(top)))
            ratio = (high + 0.05) / (low + 0.05)
            assert ratio >= 4.5, f"{text} on {surface}: {ratio:.2f}"


def test_sidebar_has_the_theme_switch():
    root = ET.fromstring(read("Views/MainWindow.axaml"))
    sidebar = root.find(f"{UI}Grid/{UI}Border")
    switch = sidebar.find(f".//{UI}ToggleSwitch")
    # the label names the current theme; the accessible name stays fixed
    assert (switch.get("OnContent"), switch.get("OffContent")) == ("Light theme", "Dark theme")
    assert switch.get("AutomationProperties.Name") == "Light theme"
    assert switch.get("IsChecked") == "{Binding IsLightTheme}"


def test_theme_is_applied_saved_and_restored():
    view_model = read("ViewModels/MainViewModel.cs")
    for part in ("_isLightTheme", "OnIsLightThemeChanged", "RequestedThemeVariant", "ThemeVariant.Light",
                 "ThemeVariant.Dark", "SpecialFolder.ApplicationData", '"specdesk-desk", "theme.txt"',
                 "File.WriteAllText(ThemeFile", "File.ReadAllText(ThemeFile", "return false"):
        assert part in view_model, part
    assert "MainViewModel.ApplyTheme(MainViewModel.LoadIsLightTheme())" in read("App.axaml.cs")
    assert 'RequestedThemeVariant="Dark"' in read("App.axaml")
