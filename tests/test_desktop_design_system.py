"""The desktop views build on one button system and one card control (there is no .NET test project)."""

import re
from pathlib import Path

DESKTOP = Path(__file__).resolve().parents[1] / "desktop"
VIEWS = sorted((DESKTOP / "Views").glob("*.axaml"))


def test_no_view_repeats_the_card_look_with_a_border():
    for view in VIEWS:
        text = view.read_text(encoding="utf-8")
        assert not re.search(r'<Border[^>]*Classes="(card|zone)"', text), view.name


def test_buttons_get_their_size_from_classes_not_from_inline_attributes():
    for view in VIEWS:
        for tag in re.findall(r"<Button\s[^>]*>", view.read_text(encoding="utf-8"), re.S):
            for attribute in ("Padding=", "FontSize=", "Height=", "Background=", "Foreground="):
                assert attribute not in tag, f"{view.name}: {tag[:70]}"


def test_the_button_variants_and_the_card_exist_once_in_the_app_styles():
    app = (DESKTOP / "App.axaml").read_text(encoding="utf-8")
    for selector in ("Button", "Button.accent", "Button.ghost", "Button.sm", "Button.lg", "Button.icon"):
        assert f'<Style Selector="{selector}">' in app, selector
    assert 'x:Key="{x:Type ctl:Card}"' in app
    assert "ctl|Card.zone" in app and "ctl|Card.modal" in app


def test_no_style_sets_the_same_property_twice():
    # Avalonia throws "Duplicate setter" when the page loads, and the whole page stays blank
    for view in [DESKTOP / "App.axaml", *VIEWS]:
        for style in re.findall(r"<Style\s[^>]*>.*?</Style>", view.read_text(encoding="utf-8"), re.S):
            style = re.sub(r"<Style.Animations>.*?</Style.Animations>", "", style, flags=re.S)  # key frames repeat properties on purpose
            props = re.findall(r'<Setter\s+Property="(\w+)"', style)
            assert len(props) == len(set(props)), f"{view.name}: {style[:60]}"