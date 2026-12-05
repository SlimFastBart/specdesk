import { useEffect, useState } from "react";
import { ApiError, createApi } from "./api";
import { IssueList } from "./IssueList";
import { StatusBar } from "./StatusBar";
import { TaskTable } from "./TaskTable";
import type { AgentState, Issue, JobRun, Task, Usage } from "./types";
import { usePolling } from "./usePolling";

interface Props {
  api?: ReturnType<typeof createApi>;
  intervalMs?: number;
  navigate?: (url: string) => void;
}

interface Data {
  tasks: Task[];
  agent: AgentState;
  runs: JobRun[];
  usage: Usage;
  now: Date;
}

function errorText(error: unknown): string {
  return error instanceof ApiError ? error.detail : String(error);
}

function setLocation(url: string) {
  window.location.href = url;
}

export function App({ api = createApi(), intervalMs = 5000, navigate = setLocation }: Props) {
  const [data, setData] = useState<Data | null>(null); // null until the first successful load
  const [error, setError] = useState<string | null>(null);
  const [issues, setIssues] = useState<Issue[] | null>(null);
  const [issuesError, setIssuesError] = useState<string | null>(null); // apart from `error`, which a poll clears
  const [pullRequestUrl, setPullRequestUrl] = useState<string | null>(null);

  // once, not with the poll: every call runs gh, and a slow one would hold up the rest of the panel
  useEffect(() => {
    api.getIssues().then(setIssues, (failure) => setIssuesError(errorText(failure)));
  }, []);

  const { refresh } = usePolling(async () => {
    try {
      const [tasks, agent, runs, usage] = await Promise.all([
        api.getTasks(),
        api.getAgent(),
        api.getHistory(),
        api.getUsage(),
      ]);
      setData({ tasks, agent, runs, usage, now: new Date() });
      setError(null);
    } catch (failure) {
      setError(errorText(failure));
    }
  }, intervalMs);

  async function run(number: string) {
    try {
      await api.queueTask(number);
    } catch (failure) {
      setError(errorText(failure));
      return; // refreshing now would remove the message at once
    }
    await refresh();
  }

  async function startIssue(number: number) {
    try {
      const { conversationId, draft } = await api.startIssueChat(number);
      navigate(`/#c=${conversationId}&draft=${encodeURIComponent(draft)}`);
    } catch (failure) {
      setError(errorText(failure));
    }
  }

  async function openPullRequest(number: string) {
    setPullRequestUrl(null); // an older link must not pass for this task's
    try {
      setPullRequestUrl(await api.openPullRequest(number));
    } catch (failure) {
      setError(errorText(failure));
    }
  }

  return (
    <main className="page">
      <header className="page-header">
        <h1>specdesk</h1>
        <a href="/">Chat</a>
      </header>
      {(error ?? issuesError) !== null && (
        <p className="error-banner" role="alert">
          {error ?? issuesError}
        </p>
      )}
      {data && (
        <>
          <StatusBar agent={data.agent} usage={data.usage} now={data.now} />
          <TaskTable
            tasks={data.tasks}
            runs={data.runs}
            agentBusy={data.agent.state === "running"}
            onRun={run}
            onPullRequest={openPullRequest}
          />
          {pullRequestUrl !== null && (
            <p>
              Pull request: <a href={pullRequestUrl}>{pullRequestUrl}</a>
            </p>
          )}
        </>
      )}
      <section aria-label="Issues">
        {issuesError !== null ? <p>Issues not available</p> : issues && <IssueList issues={issues} onStart={startIssue} />}
      </section>
    </main>
  );
}
