"""The built panel served at /panel/, from a temporary folder."""

import pytest
from fastapi.testclient import TestClient

from specdesk.api import create_app
from specdesk.store import Store


@pytest.fixture
def store():
    store = Store(":memory:")
    yield store
    store.close()


def client(store, panel_dir=None):
    return TestClient(create_app(store, lambda prompt, resume, system_prompt: iter(()), panel_dir=panel_dir))


def test_a_built_panel_is_served_and_leaves_the_api_alone(store, tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<p>the panel</p>", encoding="utf-8")
    (tmp_path / "assets" / "x.js").write_text("const x = 1;", encoding="utf-8")

    with client(store, tmp_path) as http:
        index = http.get("/panel/")
        asset = http.get("/panel/assets/x.js")
        api = http.get("/api/conversations")

    assert (index.status_code, index.text) == (200, "<p>the panel</p>")
    assert (asset.status_code, asset.text) == (200, "const x = 1;")
    assert (api.status_code, api.json()) == (200, [])


@pytest.mark.parametrize("folder", [None, "missing", "empty"])
def test_without_a_built_panel_the_address_is_not_found(store, tmp_path, folder):
    (tmp_path / "empty").mkdir()

    with client(store, folder and tmp_path / folder) as http:
        assert http.get("/panel/").status_code == 404
        assert http.get("/").status_code == 200
