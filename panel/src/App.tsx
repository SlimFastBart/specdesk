import { useState } from "react";
import { ApiError, createApi } from "./api";
import { StatusBar } from "./StatusBar";
import { TaskTable } from "./TaskTable";
import type { AgentState, JobRun, Task, Usage } from "./types";
import { usePolling } from "./usePolling";

interface Props {
  api?: ReturnType<typeof createApi>;
  intervalMs?: number;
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

export function App({ api = createApi(), intervalMs = 5000 }: Props) {
  const [data, setData] = useState<Data | null>(null); // null until the first successful load
  const [error, setError] = useState<string | null>(null);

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

  return (
    <main className="page">
      <header className="page-header">
        <h1>specdesk</h1>
        <a href="/">Chat</a>
      </header>
      {error !== null && (
        <p className="error-banner" role="alert">
          {error}
        </p>
      )}
      {data && (
        <>
          <StatusBar agent={data.agent} usage={data.usage} now={data.now} />
          <TaskTable tasks={data.tasks} runs={data.runs} agentBusy={data.agent.state === "running"} onRun={run} />
        </>
      )}
    </main>
  );
}
