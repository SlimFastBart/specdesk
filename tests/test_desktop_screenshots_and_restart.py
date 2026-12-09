"""Source checks for the desktop client's screenshot attachments and rebuild button (there is no .NET test project)."""

from pathlib import Path

DESKTOP = Path(__file__).resolve().parents[1] / "desktop"


def read(path: str) -> str:
    return (DESKTOP / path).read_text(encoding="utf-8")


def test_the_chat_can_paste_and_pick_screenshots_and_remove_them():
    view = read("Views/ChatView.axaml")
    code = read("Views/ChatView.axaml.cs")
    assert 'ItemsSource="{Binding Attachments}"' in view and "RemoveAttachment_Click" in view
    assert "Attach_Click" in view and "Ctrl+V" in view
    assert "TryGetBitmapAsync" in code and "Key.V" in code


def test_the_model_limits_match_the_server():
    model = read("ViewModels/ChatViewModel.cs")
    api = (DESKTOP.parent / "specdesk" / "api.py").read_text(encoding="utf-8")
    assert "MaxAttachments = 4" in model and "MAX_IMAGES = 4" in api
    assert "5 * 1024 * 1024" in model and "5 * 1024 * 1024" in api


def test_a_screenshot_alone_can_be_sent_and_the_client_posts_it():
    model = read("ViewModels/ChatViewModel.cs")
    client = read("Services/SpecdeskClient.cs")
    assert "Attachments.Count > 0" in model
    assert "images = pictures" in client and "Convert.ToBase64String" in client


def test_the_sidebar_has_a_rebuild_and_restart_button_only_for_a_source_build():
    window = read("Views/MainWindow.axaml")
    assert 'Command="{Binding RestartCommand}"' in window and 'IsVisible="{Binding CanRestart}"' in window
    restarter = read("Services/Restarter.cs")
    assert "SpecdeskDesk.csproj" in restarter and "Wait-Process" in restarter and "dotnet build" in restarter