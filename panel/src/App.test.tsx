import { act, fireEvent, render, screen } from "@testing-library/react";
import { ApiError } from "./api";
import { App } from "./App";
import type { AgentState, Issue, JobRun, Task, Usage } from "./types";

const NOW = new Date("2026-12-05T12:00:00Z");

const task: Task = {
  number: "007",
  slug: "a-task",
  title: "A task",
  status: "todo",
  model: "sonnet",
  turns: null,
  depends_on: "",
  verdict: null,
  started: null,
  finished: null,
};
const issue: Issue = { number: 12, title: "A bug", url: "https://example.test/12", labels: [] };
const idle: AgentState = { state: "idle", job: null, time: null, outcome: null };
const run: JobRun = { job: "007", started: "x", finished: "y", seconds: 125, outcome: null, exit: null };
const usage: Usage = {
  five_hour: 0.41,
  seven_day: 0.1,
  resets_at: NOW.getTime() / 1000 + 600,
  total_cost_usd: 1.5,
  chat_cost_usd: 1.5,
};

function fakeApi() {
  return {
    getTasks: vi.fn(async () => [task]),
    getAgent: vi.fn(async () => idle),
    getHistory: vi.fn(async () => [run]),
    getUsage: vi.fn(async () => usage),
    queueTask: vi.fn(async (_number: string) => {}),
    getIssues: vi.fn(async () => [issue]),
    startIssueChat: vi.fn(async (_number: number) => ({ conversationId: 7, draft: "Fix #12 & more\n+ 100%" })),
    openPullRequest: vi.fn(async (_number: string, _issue?: number) => "https://example.test/pull/3"),
  };
}

beforeEach(() => {
  vi.useFakeTimers();
  vi.setSystemTime(NOW);
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const advance = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));
const runButton = () => screen.getByRole<HTMLButtonElement>("button", { name: "Run" });
const alertText = () => screen.queryByRole("alert")?.textContent ?? null;

async function clickRun() {
  fireEvent.click(runButton());
  await advance(0);
}

test("loads tasks, agent, history and usage together and shows them", async () => {
  const api = fakeApi();
  let finish = (_usage: Usage) => {};
  api.getUsage.mockImplementationOnce(() => new Promise<Usage>((resolve) => (finish = resolve)));
  render(<App api={api} intervalMs={1000} />);

  // All four are asked before any of them has to answer.
  for (const load of [api.getTasks, api.getAgent, api.getHistory, api.getUsage]) {
    expect(load).toHaveBeenCalledTimes(1);
  }
  await advance(0);
  expect(screen.queryByRole("table")).toBeNull();

  await act(async () => finish(usage));
  expect(screen.getByText("Agent: idle")).toBeTruthy();
  expect(screen.getByText("5h 41%")).toBeTruthy();
  expect(screen.getByText("Chat cost $1.50")).toBeTruthy();
  expect(screen.getByText("A task")).toBeTruthy();
  expect(screen.getByText("2:05")).toBeTruthy();
  expect(runButton().disabled).toBe(false);

  api.getAgent.mockResolvedValue({ ...idle, state: "running", job: "006" });
  await advance(1000);
  expect(screen.getByText("Agent: running 006")).toBeTruthy();
  expect(runButton().disabled).toBe(true);
});

test("Run queues the task and then refreshes at once", async () => {
  const api = fakeApi();
  let queued = () => {};
  api.queueTask.mockImplementationOnce(() => new Promise<void>((resolve) => (queued = resolve)));
  render(<App api={api} intervalMs={1000} />);
  await advance(0);

  await clickRun();
  expect(api.queueTask.mock.calls).toEqual([["007"]]);
  expect(api.getTasks).toHaveBeenCalledTimes(1);

  api.getTasks.mockResolvedValue([{ ...task, status: "running" }]);
  await act(async () => queued());
  expect(api.getTasks).toHaveBeenCalledTimes(2); // no time has passed
  expect(screen.getByText("running")).toBeTruthy();
});

test("an ApiError from a load or from queuing is an alert until the next successful load", async () => {
  const api = fakeApi();
  api.getHistory.mockRejectedValueOnce(new ApiError(0, "server not reachable"));
  render(<App api={api} intervalMs={1000} />);
  await advance(0);
  expect(alertText()).toBe("server not reachable");

  await advance(1000);
  expect(alertText()).toBeNull();

  api.queueTask.mockRejectedValueOnce(new ApiError(409, "agent-busy"));
  await clickRun();
  expect(alertText()).toBe("agent-busy");
  expect(api.getTasks).toHaveBeenCalledTimes(2);

  api.getTasks.mockRejectedValueOnce(new ApiError(404, "no project folder"));
  await advance(1000);
  expect(alertText()).toBe("no project folder");
  expect(screen.getByText("A task")).toBeTruthy(); // the last good data stays

  await advance(1000);
  expect(alertText()).toBeNull();
});

async function click(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
  await advance(0);
}

test("shows the issues, links the opened pull request and navigates to the chat of an issue", async () => {
  const api = fakeApi();
  api.getTasks.mockResolvedValue([{ ...task, verdict: "GREEN" }]);
  const navigate = vi.fn();
  render(<App api={api} intervalMs={1000} navigate={navigate} />);
  await advance(0);
  expect(screen.getByText("A bug")).toBeTruthy();

  await click("Pull request");
  expect(api.openPullRequest.mock.calls).toEqual([["007"]]);
  const link = screen.getByRole("link", { name: "https://example.test/pull/3" });
  expect(link.getAttribute("href")).toBe("https://example.test/pull/3");

  await click("Make a spec");
  expect(api.startIssueChat.mock.calls).toEqual([[12]]);
  expect(navigate.mock.calls).toEqual([["/#c=7&draft=Fix%20%2312%20%26%20more%0A%2B%20100%25"]]);

  api.openPullRequest.mockRejectedValueOnce(new ApiError(409, "not-green"));
  await click("Pull request");
  expect(alertText()).toBe("not-green");
  expect(screen.queryByRole("link", { name: "https://example.test/pull/3" })).toBeNull();

  api.startIssueChat.mockRejectedValueOnce(new ApiError(502, "gh-failed: no"));
  await click("Make a spec");
  expect(alertText()).toBe("gh-failed: no");
  expect(navigate).toHaveBeenCalledTimes(1);
});

test("when the issues fail to load the rest still shows, with the error in the alert", async () => {
  const api = fakeApi();
  api.getIssues.mockRejectedValue(new ApiError(502, "gh-missing: no gh"));
  render(<App api={api} intervalMs={1000} />);
  await advance(0);

  expect(screen.getByText("A task")).toBeTruthy();
  expect(screen.getByText("Agent: idle")).toBeTruthy();
  expect(screen.getByText("Issues not available")).toBeTruthy();
  expect(alertText()).toBe("gh-missing: no gh");

  await advance(1000); // a successful poll does not hide that the issues are missing
  expect(alertText()).toBe("gh-missing: no gh");
  expect(api.getIssues).toHaveBeenCalledTimes(1);
});

test("the heading is specdesk and the Chat link points to the chat page", async () => {
  render(<App api={fakeApi()} />);
  await advance(0);

  expect(screen.getByRole("heading").textContent).toBe("specdesk");
  expect(screen.getByRole("link", { name: "Chat" }).getAttribute("href")).toBe("/");
});

test("the app uses only the api and the clock it is given, every 5 seconds by default", async () => {
  const fetchFn = vi.fn();
  vi.stubGlobal("fetch", fetchFn);
  const api = fakeApi();
  render(<App api={api} />);
  await advance(0);
  expect(screen.getByText("resets in 10m")).toBeTruthy();

  await advance(4999);
  expect(api.getTasks).toHaveBeenCalledTimes(1);
  await advance(1);
  expect(api.getTasks).toHaveBeenCalledTimes(2);

  await advance(55_000);
  expect(screen.getByText("resets in 9m")).toBeTruthy();
  await clickRun();
  expect(fetchFn).not.toHaveBeenCalled();
});
