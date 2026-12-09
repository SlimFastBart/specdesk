import { formatDuration } from "./format";
import type { JobRun, Task } from "./types";

interface Props {
  tasks: Task[];
  runs: JobRun[]; // the latest start first, as the server sends them
  agentBusy: boolean;
  onRun: (number: string) => void;
  onPullRequest: (number: string) => void;
}

function Chip({ value }: { value: string | null }) {
  if (!value) return "-";
  return <span className={`chip chip-${value.toLowerCase().replaceAll(" ", "-")}`}>{value}</span>;
}

export function TaskTable({ tasks, runs, agentBusy, onRun, onPullRequest }: Props) {
  if (tasks.length === 0) return <p>No tasks yet</p>;
  return (
    <table className="tasks">
      <thead>
        <tr>
          <th>Number</th>
          <th>Title</th>
          <th>Status</th>
          <th>Verdict</th>
          <th>Duration</th>
          <th />
          <th />
        </tr>
      </thead>
      <tbody>
        {tasks.map((task) => (
          <tr key={task.number}>
            <td>{task.number}</td>
            <td>{task.title}</td>
            <td>
              <Chip value={task.status} />
            </td>
            <td>
              <Chip value={task.verdict} />
            </td>
            <td>{formatDuration(runs.find((run) => run.job === task.number)?.seconds ?? null)}</td>
            <td>
              {task.status.toLowerCase() === "todo" && task.verdict === null && (
                <button type="button" disabled={agentBusy} onClick={() => onRun(task.number)}>
                  Run
                </button>
              )}
            </td>
            <td>
              {task.verdict === "GREEN" && (
                <button type="button" disabled={agentBusy} onClick={() => onPullRequest(task.number)}>
                  Pull request
                </button>
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
