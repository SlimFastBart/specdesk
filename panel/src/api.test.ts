// @vitest-environment node
import { ApiError, createApi } from "./api";

function fakeFetch(body: unknown, init: ResponseInit = {}) {
  return vi.fn<typeof fetch>(async () => new Response(JSON.stringify(body), init));
}

async function failure(promise: Promise<unknown>): Promise<ApiError> {
  const error = await promise.then(
    () => undefined,
    (reason: unknown) => reason,
  );
  expect(error).toBeInstanceOf(ApiError);
  return error as ApiError;
}

test("each getter calls its route and returns the parsed data", async () => {
  const task = { number: "020", turns: null };
  const run = { job: "020", exit: 0 };
  const agent = { state: "idle", job: "020" };
  const usage = { five_hour: null, total_cost_usd: 1.5 };

  const tasks = fakeFetch({ tasks: [task] });
  expect(await createApi(tasks).getTasks()).toEqual([task]);
  expect(tasks.mock.calls).toEqual([["/api/tasks"]]);

  const history = fakeFetch({ runs: [run] });
  expect(await createApi(history).getHistory()).toEqual([run]);
  expect(history.mock.calls).toEqual([["/api/history"]]);

  const state = fakeFetch(agent);
  expect(await createApi(state).getAgent()).toEqual(agent);
  expect(state.mock.calls).toEqual([["/api/agent"]]);

  const spent = fakeFetch(usage);
  expect(await createApi(spent).getUsage()).toEqual(usage);
  expect(spent.mock.calls).toEqual([["/api/usage"]]);
});

test("queueTask posts to the run route and resolves with no value on 202", async () => {
  const fetchFn = fakeFetch({ queued: "020" }, { status: 202 });

  await expect(createApi(fetchFn).queueTask("020")).resolves.toBeUndefined();
  expect(fetchFn.mock.calls).toEqual([["/api/tasks/020/run", { method: "POST" }]]);
});

test("a failed response or a failed fetch throws ApiError", async () => {
  const refused = fakeFetch({ detail: "agent-busy" }, { status: 409, statusText: "Conflict" });
  expect(await failure(createApi(refused).queueTask("020"))).toMatchObject({ status: 409, detail: "agent-busy" });

  const listDetail = fakeFetch({ detail: [{ msg: "bad" }] }, { status: 422, statusText: "Unprocessable Entity" });
  expect(await failure(createApi(listDetail).getTasks())).toMatchObject({
    status: 422,
    detail: "Unprocessable Entity",
  });

  const notJson = vi.fn<typeof fetch>(async () => new Response("<html>", { status: 400, statusText: "Bad Request" }));
  expect(await failure(createApi(notJson).getAgent())).toMatchObject({ status: 400, detail: "Bad Request" });

  const offline = vi.fn<typeof fetch>(async () => {
    throw new TypeError("fetch failed");
  });
  expect(await failure(createApi(offline).getUsage())).toMatchObject({ status: 0, message: "server not reachable" });
});

test("the issue and pull request calls use their routes and map the answers", async () => {
  const issue = { number: 12, title: "A bug", url: "https://example.test/12", labels: ["bug"] };
  const issues = fakeFetch({ issues: [issue] });
  expect(await createApi(issues).getIssues()).toEqual([issue]);
  expect(issues.mock.calls).toEqual([["/api/issues"]]);

  const chat = fakeFetch({ conversation_id: 7, draft: "Issue text" }, { status: 201 });
  expect(await createApi(chat).startIssueChat(12)).toEqual({ conversationId: 7, draft: "Issue text" });
  expect(chat.mock.calls).toEqual([["/api/issues/12/conversation", { method: "POST" }]]);

  const url = "https://example.test/pull/3";
  const post = { method: "POST", headers: { "Content-Type": "application/json" } };
  const withIssue = fakeFetch({ url }, { status: 201 });
  expect(await createApi(withIssue).openPullRequest("026", 12)).toBe(url);
  expect(withIssue.mock.calls).toEqual([["/api/tasks/026/pr", { ...post, body: '{"issue":12}' }]]);

  const without = fakeFetch({ url }, { status: 201 });
  expect(await createApi(without).openPullRequest("026")).toBe(url);
  expect(without.mock.calls).toEqual([["/api/tasks/026/pr", { ...post, body: "{}" }]]);

  const refused = fakeFetch({ detail: "not-green" }, { status: 409 });
  expect(await failure(createApi(refused).openPullRequest("026"))).toMatchObject({ status: 409, detail: "not-green" });
  const broken = fakeFetch({ detail: "gh-failed: no" }, { status: 502 });
  expect(await failure(createApi(broken).getIssues())).toMatchObject({ status: 502, detail: "gh-failed: no" });
  expect(await failure(createApi(broken).startIssueChat(12))).toMatchObject({ status: 502 });
});

test("the task number is encoded into the URL", async () => {
  const fetchFn = fakeFetch({}, { status: 202 });

  await createApi(fetchFn).queueTask("../a b?#");
  expect(fetchFn.mock.calls[0]?.[0]).toBe("/api/tasks/..%2Fa%20b%3F%23/run");
});

test("the client works without window or document and uses only the fetch it is given", async () => {
  // this file runs in the node environment, so touching either of them would throw
  expect(typeof window).toBe("undefined");
  expect(typeof document).toBe("undefined");
  const real = vi.fn();
  vi.stubGlobal("fetch", real);
  const first = fakeFetch({ tasks: [] });
  const second = fakeFetch({ tasks: [] });
  const one = createApi(first);
  const two = createApi(second);

  await one.getTasks();
  await two.getTasks();
  await one.getTasks();

  expect(first).toHaveBeenCalledTimes(2);
  expect(second).toHaveBeenCalledTimes(1);
  expect(real).not.toHaveBeenCalled();
  vi.unstubAllGlobals();
});
