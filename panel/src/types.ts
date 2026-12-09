// The JSON of the server's routes; the source is specdesk/api.py.

export interface Task {
  number: string;
  slug: string;
  title: string;
  status: string;
  model: string;
  turns: number | null;
  depends_on: string;
  verdict: string | null;
  started: string | null;
  finished: string | null;
}

export interface AgentState {
  state: "running" | "idle" | "unknown";
  job: string | null;
  time: string | null;
  outcome: string | null;
}

export interface JobRun {
  job: string;
  started: string;
  finished: string | null;
  seconds: number | null;
  outcome: string | null;
  exit: number | null;
}

export interface Issue {
  number: number;
  title: string;
  url: string;
  labels: string[];
}

export interface Usage {
  five_hour: number | null;
  seven_day: number | null;
  resets_at: number | null;
  total_cost_usd: number;
  chat_cost_usd: number;
}
