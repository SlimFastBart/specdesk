import type { AgentState, Usage } from "./types";

interface Props {
  agent: AgentState | null; // null without a project
  usage: Usage | null;
  now: Date;
}

function agentText(agent: AgentState | null): string {
  if (!agent) return "no project";
  if (agent.state === "running" && agent.job) return `running ${agent.job}`;
  return agent.state === "idle" ? "idle" : "unknown";
}

/** Minutes are rounded up, so a reset still ahead never reads `0m`. */
function resetText(resetsAt: number, now: Date): string {
  const minutes = Math.ceil((resetsAt * 1000 - now.getTime()) / 60_000);
  if (minutes <= 0) return "resets now";
  if (minutes < 60) return `resets in ${minutes}m`;
  return `resets in ${Math.floor(minutes / 60)}h ${String(minutes % 60).padStart(2, "0")}m`;
}

function Meter({ label, value, high = false }: { label: string; value: number | null; high?: boolean }) {
  const percent = value === null ? undefined : Math.round(value * 100);
  return (
    <span
      className={high ? "meter meter-high" : "meter"}
      role="meter"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={percent}
    >
      {percent === undefined ? `${label} -` : `${label} ${percent}%`}
    </span>
  );
}

export function StatusBar({ agent, usage, now }: Props) {
  const fiveHour = usage?.five_hour ?? null;
  const resetsAt = usage?.resets_at ?? null;
  const cost = usage?.chat_cost_usd;
  return (
    <div className="status-bar">
      <span>Agent: {agentText(agent)}</span>
      <Meter label="5h" value={fiveHour} high={fiveHour !== null && fiveHour >= 0.8} />
      {resetsAt !== null && <span>{resetText(resetsAt, now)}</span>}
      <Meter label="7d" value={usage?.seven_day ?? null} />
      <span>Chat cost {cost === undefined ? "-" : `$${cost.toFixed(2)}`}</span>
    </div>
  );
}
