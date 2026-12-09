import base64
import json

import pytest
from fastapi.testclient import TestClient

from specdesk.api import create_app
from specdesk.runner import ClaudeError
from specdesk.store import Store
from specdesk.stream import StreamEvent

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16


class Runner:
    def __init__(self):
        self.prompts = []

    def __call__(self, prompt, resume, system_prompt):
        self.prompts.append(prompt)
        yield StreamEvent("session", session_id="s1")
        yield StreamEvent("text", text="Got it.")
        yield StreamEvent("result", text="Got it.", session_id="s1", cost_usd=0.0)


@pytest.fixture
def parts(tmp_path):
    store = Store(":memory:")
    runner = Runner()
    app = create_app(store, runner, attachments_dir=tmp_path / "attachments")
    with TestClient(app) as client:
        conversation = client.post("/api/conversations", json={}).json()["id"]
        yield client, conversation, runner, store, tmp_path
    store.close()


def image(data=PNG, name="shot.png"):
    return {"name": name, "data": base64.b64encode(data).decode()}


def post(client, conversation, **body):
    return client.post(f"/api/conversations/{conversation}/messages", json=body)


def test_a_screenshot_is_saved_and_its_path_goes_to_the_model(parts):
    client, conversation, runner, store, tmp_path = parts
    response = post(client, conversation, text="the button is cut off", images=[image()])
    assert response.status_code == 200
    saved = list((tmp_path / "attachments" / str(conversation)).iterdir())
    assert len(saved) == 1 and saved[0].read_bytes() == PNG
    assert "the button is cut off" in runner.prompts[0]
    assert str(saved[0]) in runner.prompts[0]


def test_the_chat_history_names_the_screenshot_without_its_path(parts):
    client, conversation, runner, store, tmp_path = parts
    post(client, conversation, text="look", images=[image(name="queue.png")])
    first = store.messages(conversation)[0]
    assert first.role == "user"
    assert "look" in first.text and "queue.png" in first.text
    assert str(tmp_path) not in first.text


def test_a_screenshot_alone_is_a_message(parts):
    client, conversation, runner, store, tmp_path = parts
    assert post(client, conversation, text="", images=[image()]).status_code == 200


def test_text_that_is_not_an_image_is_refused(parts):
    client, conversation, runner, store, tmp_path = parts
    response = post(client, conversation, text="x", images=[image(b"MZ not an image")])
    assert response.status_code == 422
    assert runner.prompts == []
    assert not (tmp_path / "attachments").exists()


def test_too_many_or_too_large_screenshots_are_refused(parts):
    client, conversation, runner, store, tmp_path = parts
    assert post(client, conversation, text="x", images=[image()] * 5).status_code == 422
    big = PNG + b"\x00" * (5 * 1024 * 1024)
    assert post(client, conversation, text="x", images=[image(big)]).status_code == 422


def test_screenshots_need_a_folder_to_be_saved_in():
    store = Store(":memory:")
    with TestClient(create_app(store, Runner())) as client:
        conversation = client.post("/api/conversations", json={}).json()["id"]
        assert post(client, conversation, text="x", images=[image()]).status_code == 422
    store.close()


def test_a_message_without_text_and_images_is_still_refused(parts):
    client, conversation, runner, store, tmp_path = parts
    assert post(client, conversation, text="  ").status_code == 422