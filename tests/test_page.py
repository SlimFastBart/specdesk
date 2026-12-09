"""The chat page, checked as text; no browser runs here."""

import re
from pathlib import Path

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


def function(html, name):
    """The text of one top-level function of the page script."""
    match = re.search(rf"^(?:async )?function {name}\(.*?^\}}", html, re.M | re.S)
    assert match, f"no function {name}"
    return match[0]


def test_questions_are_numbered_inputs_sent_as_one_message(html):
    shown = function(html, "addQuestions")
    assert 'createElement("ol")' in shown
    assert 'createElement("input")' in shown
    assert 'textContent = "Send answers"' in shown
    assert "messages.append(" in shown
    assert "`${index + 1}. ${field.value.trim()}`" in shown
    assert '.join("\\n")' in shown
    assert "run(() => sendMessage(" in shown
    assert re.search(r'name === "questions"\)[^;]*addQuestions\(data\.items\)', html)


def test_a_spec_opens_the_panel_with_problems_blocking_approval(html):
    assert '<pre id="spec-text"' in html
    assert '<ul id="spec-problems"' in html
    assert re.search(r'<button id="approve"[^>]*>Approve</button>', html)
    assert re.search(r'<button id="reject"[^>]*>Reject</button>', html)
    shown = function(html, "showDraft")
    assert 'byId("spec-text").textContent = draft.markdown' in shown
    assert 'byId("spec-problems").replaceChildren(' in shown
    assert 'byId("spec-problems").hidden = draft.problems.length === 0' in shown
    assert "specPanel.hidden = false" in shown
    assert "approve.disabled = busy || openDraft.problems.length > 0" in html
    assert re.search(r'name === "spec"\)[^;]*showDraft\(\{ id: data\.draft_id', html)


def test_approve_and_reject_call_the_server_and_report_in_the_status_area(html):
    assert 'id="status"' in html
    approved = function(html, "approveDraft")
    assert "fetch(`/api/conversations/${current}/draft/approve`" in approved
    assert "JSON.stringify({ draft_id: openDraft.id })" in approved
    assert re.search(r"showStatus\(`[^`]*\$\{written\.path\}`\)", approved)
    rejected = function(html, "rejectDraft")
    assert "fetch(`/api/conversations/${current}/draft/reject`" in rejected
    assert "hideDraft()" in rejected
    assert "run(approveDraft, showStatus)" in html
    assert "run(rejectDraft, showStatus)" in html
    # the server's own words, not only the status code
    assert "body.detail" in function(html, "checked")


def test_opening_a_conversation_loads_its_open_draft(html):
    opened = function(html, "openConversation")
    assert "hideDraft()" in opened
    assert "await loadDraft(id)" in opened
    loaded = function(html, "loadDraft")
    assert "fetch(`/api/conversations/${id}/draft`)" in loaded
    assert "response.status === 404" in loaded
    assert 'if (draft.status === "draft") showDraft(draft)' in loaded


def test_an_unreachable_server_is_reported_once(html):
    assert '"Server not reachable. Start it with python -m specdesk"' in html
    # every fetch goes through the translation of the browser's error
    assert len(re.findall(r"\bfetch\(", html)) == len(re.findall(r"(?:reached|getJson)\(fetch\(", html))
    assert "await reached(request)" in function(html, "getJson")
    # after a failed attempt the follow-up requests are skipped, so they add no second message
    assert "if (error.message === UNREACHABLE) return;" in function(html, "run")


def test_page_shows_the_project_context_line(html):
    assert html.count('id="project"') == 1
    shown = function(html, "refreshContext")
    assert 'fetch("/api/context")' in shown
    assert (
        'byId("project").textContent = '
        '`Project: ${context.project} · tests: ${context.test_command ?? "none"} · next: ${context.next_number}`'
    ) in shown
    # without a project folder: an empty line and no error
    assert re.search(r'if \(response\.status === 404\) \{\s*byId\("project"\)\.textContent = "";\s*return;', shown)
    assert shown.index("response.status === 404") < shown.index("checked(response)")
    # loaded with the page and again after every action, so the next number follows an approval
    assert "await refreshContext();" in function(html, "run")


def test_page_links_to_the_panel(html):
    # written in the markup itself, so no script has to insert it
    assert len(re.findall(r'<a href="/panel/"[^>]*>Panel</a>', html.split("<script>")[0])) == 1
    assert "innerHTML" not in html


def test_a_hash_with_conversation_and_draft_fills_the_box_without_sending(html):
    opened = function(html, "openFromHash")
    assert "new URLSearchParams(location.hash.slice(1))" in opened
    assert 'params.get("c")' in opened
    assert 'params.get("draft")' in opened
    # without both parts nothing happens
    guard = "if (!/^[0-9]+$/.test(id) || draft === null) return;"
    assert opened.index(guard) < opened.index("await openConversation(Number(id));")
    assert opened.index("await openConversation(Number(id));") < opened.index("input.value = draft;")
    for sending in ("sendMessage", "submit", "send.click", "fetch("):
        assert sending not in opened
    assert "run(openFromHash);" in html


def test_start_script_passes_project_and_port():
    script = (Path(__file__).parents[1] / "scripts" / "start.ps1").read_text(encoding="utf-8")
    assert "[string]$Project = (Get-Location).Path" in script
    assert "[int]$Port = 8731" in script
    assert "python -m specdesk --project $Project --port $Port" in script


def test_page_has_the_old_and_the_new_ids(html):
    old = ("input", "send", "messages", "conversations", "usage")
    new = ("spec-panel", "spec-text", "spec-problems", "approve", "reject")
    for element in old + new:
        assert html.count(f'id="{element}"') == 1
