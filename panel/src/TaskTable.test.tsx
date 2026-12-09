import { fireEvent, render, screen } from "@testing-library/react";
import { TaskTable } from "./TaskTable";
import type { JobRun, Task } from "./types";

function task(fields: Partial<Task>): Task {
  return {
    number: "001",
    slug: "a-task",
    title: "A task",
    status: "todo",
    model: "sonnet",
    turns: null,
    depends_on: "",
    verdict: null,
    started: null,
    finished: null,
    ...fields,
  };
}

function run(job: string, seconds: number | null): JobRun {
  const finished = seconds === null ? null : "2026-12-05T11:00:00";
  return { job, started: "2026-12-05T10:00:00", finished, seconds, outcome: null, exit: null };
}

function table(props: Partial<Parameters<typeof TaskTable>[0]>) {
  return <TaskTable tasks={[]} runs={[]} agentBusy={false} onRun={() => {}} onPullRequest={() => {}} {...props} />;
}

/** The text of the first five cells of each body row. */
function rows(container: HTMLElement) {
  return [...container.querySelectorAll("tbody tr")].map((row) =>
    [...row.querySelectorAll("td")].slice(0, 5).map((cell) => cell.textContent),
  );
}

test("one row per task in the given order with number, title, status, verdict and newest duration", () => {
  const tasks = [
    task({ number: "003", title: "Third", status: "done", verdict: "GREEN" }),
    task({ number: "001", title: "First", status: "running" }),
    task({ number: "002", title: "Second", status: "todo" }),
  ];
  // As the server sends them: the latest start first.
  const runs = [run("001", null), run("003", 125), run("003", 9), run("001", 60)];

  const { container } = render(table({ tasks, runs }));

  expect(rows(container)).toEqual([
    ["003", "Third", "done", "GREEN", "2:05"],
    ["001", "First", "running", "-", "-"],
    ["002", "Second", "todo", "-", "-"],
  ]);
});

test("status and verdict are chips with a class from the value, and an empty status shows -", () => {
  const tasks = [task({ status: "In Review now", verdict: "NEEDS-EYES" }), task({ number: "002", status: "" })];

  const { container } = render(table({ tasks }));

  expect(screen.getByText("In Review now").className).toBe("chip chip-in-review-now");
  expect(screen.getByText("NEEDS-EYES").className).toBe("chip chip-needs-eyes");
  expect(rows(container)[1]?.[2]).toBe("-");
  expect(container.querySelectorAll(".chip")).toHaveLength(2);
});

test("only a todo row has a Run button, disabled while the agent is busy, that calls onRun once", () => {
  const tasks = [
    task({ number: "001", status: "done" }),
    task({ number: "002", status: "ToDo" }),
    task({ number: "003", status: "" }),
  ];
  const onRun = vi.fn();
  const { rerender } = render(table({ tasks, onRun, agentBusy: true }));

  const button = screen.getByRole<HTMLButtonElement>("button", { name: "Run" });
  expect(button.closest("tr")?.querySelector("td")?.textContent).toBe("002");
  expect(button.disabled).toBe(true);
  fireEvent.click(button);
  expect(onRun).not.toHaveBeenCalled();

  rerender(table({ tasks, onRun, agentBusy: false }));
  expect(button.disabled).toBe(false);
  fireEvent.click(button);
  expect(onRun.mock.calls).toEqual([["002"]]);
});

test("a todo task has a Run button only while it has no verdict", () => {
  const tasks = [
    task({ number: "001", verdict: null }),
    task({ number: "002", verdict: "GREEN" }),
    task({ number: "003", verdict: "NEEDS-EYES" }),
    task({ number: "004", verdict: "RED" }),
  ];

  render(table({ tasks }));

  const buttons = screen.getAllByRole("button", { name: "Run" });
  expect(buttons.map((button) => button.closest("tr")?.querySelector("td")?.textContent)).toEqual(["001"]);
});

test("a todo row with a verdict shows its chips and an empty action cell", () => {
  const { container } = render(table({ tasks: [task({ verdict: "GREEN" })] }));

  expect(rows(container)).toEqual([["001", "A task", "todo", "GREEN", "-"]]);
  expect(screen.getByText("todo").className).toBe("chip chip-todo");
  expect(screen.getByText("GREEN").className).toBe("chip chip-green");
  expect(container.querySelector("tbody td:nth-child(6)")?.innerHTML).toBe("");
});

test("only a GREEN row has a Pull request button, disabled while the agent is busy, that calls onPullRequest once", () => {
  const tasks = [
    task({ number: "001", verdict: null }),
    task({ number: "002", status: "done", verdict: "GREEN" }),
    task({ number: "003", verdict: "NEEDS-EYES" }),
    task({ number: "004", verdict: "RED" }),
  ];
  const onPullRequest = vi.fn();
  const { rerender } = render(table({ tasks, onPullRequest, agentBusy: true }));

  const button = screen.getByRole<HTMLButtonElement>("button", { name: "Pull request" });
  expect(button.closest("tr")?.querySelector("td")?.textContent).toBe("002");
  expect(button.disabled).toBe(true);
  fireEvent.click(button);
  expect(onPullRequest).not.toHaveBeenCalled();

  rerender(table({ tasks, onPullRequest, agentBusy: false }));
  expect(button.disabled).toBe(false);
  fireEvent.click(button);
  expect(onPullRequest.mock.calls).toEqual([["002"]]);
});

test("no tasks renders No tasks yet", () => {
  render(table({ tasks: [] }));

  expect(screen.getByText("No tasks yet")).toBeTruthy();
  expect(screen.queryByRole("table")).toBeNull();
});

test("the component fetches nothing and shows only what its current props say", () => {
  const fetchFn = vi.fn();
  vi.stubGlobal("fetch", fetchFn);
  const onRun = vi.fn();
  const { container, rerender } = render(table({ tasks: [task({})], onRun }));

  fireEvent.click(screen.getByRole("button", { name: "Run" }));
  expect(screen.getByRole<HTMLButtonElement>("button", { name: "Run" }).disabled).toBe(false);

  rerender(table({ tasks: [task({ title: "Renamed", status: "done" })], runs: [run("001", 9)], onRun }));
  expect(rows(container)).toEqual([["001", "Renamed", "done", "-", "0:09"]]);
  expect(screen.queryByRole("button")).toBeNull();
  expect(fetchFn).not.toHaveBeenCalled();
  vi.unstubAllGlobals();
});
