import { render, screen } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { StatusBar } from "./StatusBar";
import type { AgentState, Usage } from "./types";

const NOW = new Date("2026-12-05T10:00:00Z");

function agent(state: AgentState["state"], job: string | null): AgentState {
  return { state, job, time: null, outcome: null };
}

function usage(fields: Partial<Usage>): Usage {
  return { five_hour: null, seven_day: null, resets_at: null, total_cost_usd: 0, chat_cost_usd: 0, ...fields };
}

function bar(props: Partial<Parameters<typeof StatusBar>[0]>) {
  return <StatusBar agent={null} usage={usage({})} now={NOW} {...props} />;
}

test("the agent line says running with the job, idle, unknown or no project", () => {
  const { rerender } = render(bar({ agent: agent("running", "019") }));
  expect(screen.getByText(/^Agent:/).textContent).toBe("Agent: running 019");

  const cases: [AgentState | null, string][] = [
    [agent("idle", null), "Agent: idle"],
    [agent("unknown", null), "Agent: unknown"],
    [agent("running", null), "Agent: unknown"],
    [null, "Agent: no project"],
  ];
  for (const [state, text] of cases) {
    rerender(bar({ agent: state }));
    expect(screen.getByText(/^Agent:/).textContent).toBe(text);
  }
});

test("each window is a meter with a rounded percent, or - without a value", () => {
  const meters = () => screen.getAllByRole("meter").map((m) => [m.textContent, m.getAttribute("aria-valuenow")]);
  const { rerender } = render(bar({ usage: usage({ five_hour: 0.406, seven_day: 0.174 }) }));
  expect(meters()).toEqual([
    ["5h 41%", "41"],
    ["7d 17%", "17"],
  ]);

  rerender(bar({ usage: usage({ five_hour: 0, seven_day: null }) }));
  expect(meters()).toEqual([
    ["5h 0%", "0"],
    ["7d -", null],
  ]);

  rerender(bar({ usage: null }));
  expect(meters()).toEqual([
    ["5h -", null],
    ["7d -", null],
  ]);
});

test("only the 5-hour meter gets meter-high, from 0.8 on", () => {
  const high = () => screen.getAllByRole("meter").map((m) => m.classList.contains("meter-high"));
  const { rerender } = render(bar({ usage: usage({ five_hour: 0.8, seven_day: 0.95 }) }));
  expect(high()).toEqual([true, false]);

  rerender(bar({ usage: usage({ five_hour: 1 }) }));
  expect(high()).toEqual([true, false]);

  rerender(bar({ usage: usage({ five_hour: 0.799 }) }));
  expect(high()).toEqual([false, false]);

  rerender(bar({ usage: usage({ five_hour: null }) }));
  expect(high()).toEqual([false, false]);
});

test("the reset time is counted from now, and nothing shows without one", () => {
  const at = (seconds: number) => usage({ resets_at: NOW.getTime() / 1000 + seconds });
  const { rerender } = render(bar({}));
  expect(screen.queryByText(/^resets/)).toBeNull();

  const cases: [number, string][] = [
    [2 * 3600 + 5 * 60, "resets in 2h 05m"],
    [3600, "resets in 1h 00m"],
    [9 * 60, "resets in 9m"],
    [30, "resets in 1m"],
    [0, "resets now"],
    [-600, "resets now"],
  ];
  for (const [seconds, text] of cases) {
    rerender(bar({ usage: at(seconds) }));
    expect(screen.getByText(/^resets/).textContent).toBe(text);
  }
});

test("the chat cost has two decimals, or - when missing", () => {
  const cost = () => screen.getByText(/^Chat cost/).textContent;
  const { rerender } = render(bar({ usage: usage({ chat_cost_usd: 1.234, total_cost_usd: 9 }) }));
  expect(cost()).toBe("Chat cost $1.23");

  rerender(bar({ usage: usage({ chat_cost_usd: 0 }) }));
  expect(cost()).toBe("Chat cost $0.00");

  rerender(bar({ usage: null }));
  expect(cost()).toBe("Chat cost -");
});

test("the bar renders from its props only: no fetch, no timer, no Date.now()", () => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date("2030-01-01T00:00:00Z"));
  const fetchFn = vi.fn();
  vi.stubGlobal("fetch", fetchFn);
  const dateNow = vi.spyOn(Date, "now");
  const timeout = vi.spyOn(globalThis, "setTimeout");
  const interval = vi.spyOn(globalThis, "setInterval");

  const html = renderToStaticMarkup(bar({ usage: usage({ resets_at: NOW.getTime() / 1000 + 540 }) }));

  expect(html).toContain("resets in 9m");
  expect(fetchFn).not.toHaveBeenCalled();
  expect(dateNow).not.toHaveBeenCalled();
  expect(timeout).not.toHaveBeenCalled();
  expect(interval).not.toHaveBeenCalled();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});
