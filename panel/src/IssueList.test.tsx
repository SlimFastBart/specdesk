import { fireEvent, render, screen } from "@testing-library/react";
import { IssueList } from "./IssueList";
import type { Issue } from "./types";

const issues: Issue[] = [
  { number: 12, title: "A bug", url: "https://example.test/12", labels: ["bug", "ui"] },
  { number: 3, title: "A wish", url: "https://example.test/3", labels: [] },
];

test("one row per issue with number, title, label chips and a Make a spec button", () => {
  const onStart = vi.fn();
  render(<IssueList issues={issues} onStart={onStart} />);

  const rows = screen.getAllByRole("listitem");
  expect(rows).toHaveLength(2);
  expect(rows[0]?.textContent).toContain("#12 A bug");
  expect(rows[1]?.textContent).toContain("#3 A wish");
  expect([...(rows[0]?.querySelectorAll(".chip") ?? [])].map((chip) => chip.textContent)).toEqual(["bug", "ui"]);
  expect(rows[1]?.querySelectorAll(".chip")).toHaveLength(0);

  const buttons = screen.getAllByRole("button", { name: "Make a spec" });
  expect(buttons).toHaveLength(2);
  fireEvent.click(buttons[1]!);
  expect(onStart.mock.calls).toEqual([[3]]);
});

test("no issues shows No open issues", () => {
  render(<IssueList issues={[]} onStart={() => {}} />);

  expect(screen.getByText("No open issues")).toBeTruthy();
  expect(screen.queryByRole("listitem")).toBeNull();
});
