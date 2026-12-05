"""The chat page, checked as text; no browser runs here."""

import re

import pytest
from fastapi.testclient import TestClient

from specdesk.api import create_app
from specdesk.store import Store


@pytest.fixture
def response():
    store = Store(":memory:")
    with TestClient(create_app(store, lambda prompt, resume: iter(()))) as client:
        yield client.get("/")
    store.close()


@pytest.fixture
def html(response):
    return response.text


def test_root_serves_the_page(response):
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    # self-contained: nothing is loaded from elsewhere
    assert not re.search(r"<link\b|\bsrc=|https?://|@import", response.text)


def test_page_has_the_chat_elements(html):
    for element in ("input", "send", "messages", "conversations", "usage"):
        assert f'id="{element}"' in html


def test_page_streams_the_answer_with_a_reader(html):
    assert re.search(r"fetch\(`/api/conversations/\$\{\w+\}/messages`", html)
    assert "response.body.getReader()" in html
    assert re.search(r"while \(true\) \{\s*const \{ value, done \} = await reader\.read\(\);", html)
    assert re.search(r'name === "text"\) \{[^}]*answer\.textContent \+= data\.text', html)


def test_page_shows_usage_cost_and_errors(html):
    assert 'fetch("/api/usage")' in html
    assert "fiveHour = data.five_hour" in html
    assert "Math.round(fiveHour * 100)}%" in html
    assert "totalCost = data.total_cost_usd" in html
    assert re.search(r'name === "usage"\)[^;]*showUsage\(data\)', html)
    assert re.search(r'name === "error"\)[^;]*addMessage\("error", data\.message\)', html)


def test_page_never_inserts_text_as_html(html):
    for unsafe in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
        assert unsafe not in html
    assert "textContent" in html
