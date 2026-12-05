import type { AgentState, Issue, JobRun, Task, Usage } from "./types";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: string,
  ) {
    super(detail);
    this.name = "ApiError";
  }
}

export function createApi(fetchFn: typeof fetch = fetch) {
  async function request(path: string, init?: RequestInit): Promise<Response> {
    let response: Response;
    try {
      response = await (init ? fetchFn(path, init) : fetchFn(path));
    } catch {
      throw new ApiError(0, "server not reachable");
    }
    if (response.status >= 400) {
      const body = await response.json().catch(() => null);
      throw new ApiError(response.status, typeof body?.detail === "string" ? body.detail : response.statusText);
    }
    return response;
  }

  async function get<T>(path: string): Promise<T> {
    return (await request(path)).json();
  }

  return {
    getTasks: async () => (await get<{ tasks: Task[] }>("/api/tasks")).tasks,
    getAgent: () => get<AgentState>("/api/agent"),
    getHistory: async () => (await get<{ runs: JobRun[] }>("/api/history")).runs,
    getUsage: () => get<Usage>("/api/usage"),
    queueTask: async (number: string): Promise<void> => {
      await request(`/api/tasks/${encodeURIComponent(number)}/run`, { method: "POST" });
    },
    getIssues: async () => (await get<{ issues: Issue[] }>("/api/issues")).issues,
    startIssueChat: async (number: number) => {
      const response = await request(`/api/issues/${number}/conversation`, { method: "POST" });
      const body: { conversation_id: number; draft: string } = await response.json();
      return { conversationId: body.conversation_id, draft: body.draft };
    },
    openPullRequest: async (number: string, issue?: number): Promise<string> => {
      // the route requires a JSON body; JSON.stringify leaves an omitted issue out of it
      const response = await request(`/api/tasks/${encodeURIComponent(number)}/pr`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ issue }),
      });
      return ((await response.json()) as { url: string }).url;
    },
  };
}
