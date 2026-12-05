import type { Issue } from "./types";

interface Props {
  issues: Issue[];
  onStart: (number: number) => void;
}

export function IssueList({ issues, onStart }: Props) {
  if (issues.length === 0) return <p>No open issues</p>;
  return (
    <ul className="issues">
      {issues.map((issue) => (
        <li key={issue.number}>
          <span>#{issue.number}</span> <span>{issue.title}</span>{" "}
          {issue.labels.map((label) => (
            <span key={label} className="chip">
              {label}
            </span>
          ))}{" "}
          <button type="button" onClick={() => onStart(issue.number)}>
            Make a spec
          </button>
        </li>
      ))}
    </ul>
  );
}
