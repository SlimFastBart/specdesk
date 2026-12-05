// @vitest-environment node
import { formatDuration } from "./format";

test("formatDuration gives m:ss, h:mm:ss from one hour and - for null", () => {
  expect(formatDuration(0)).toBe("0:00");
  expect(formatDuration(9)).toBe("0:09");
  expect(formatDuration(125)).toBe("2:05");
  expect(formatDuration(3599)).toBe("59:59");
  expect(formatDuration(3600)).toBe("1:00:00");
  expect(formatDuration(36_309)).toBe("10:05:09");
  expect(formatDuration(null)).toBe("-");
});
