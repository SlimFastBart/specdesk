import { act, renderHook } from "@testing-library/react";
import { usePolling } from "./usePolling";

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

const advance = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));

/** A load whose calls stay running until the test ends them. */
function slowLoad() {
  const ends: (() => void)[] = [];
  const load = vi.fn(() => new Promise<void>((resolve) => ends.push(resolve)));
  const end = (call: number) =>
    act(async () => {
      ends[call]?.();
    });
  return { load, end };
}

test("polls at start and every interval, never overlaps, and stops on unmount", async () => {
  const { load, end } = slowLoad();
  const { unmount } = renderHook(() => usePolling(load, 1000));
  expect(load).toHaveBeenCalledTimes(1);

  await advance(3000);
  expect(load).toHaveBeenCalledTimes(1);

  await end(0);
  expect(load).toHaveBeenCalledTimes(1);
  await advance(1000);
  expect(load).toHaveBeenCalledTimes(2);

  await end(1);
  await advance(999);
  expect(load).toHaveBeenCalledTimes(2);
  await advance(1);
  expect(load).toHaveBeenCalledTimes(3);

  await end(2);
  unmount();
  await advance(5000);
  expect(load).toHaveBeenCalledTimes(3);
  expect(vi.getTimerCount()).toBe(0);
});

test("refresh calls load at once and returns its promise, after the running call if there is one", async () => {
  const { load, end } = slowLoad();
  const { result } = renderHook(() => usePolling(load, 1000));
  await end(0);

  const done = vi.fn();
  void result.current.refresh().then(done);
  expect(load).toHaveBeenCalledTimes(2);
  await advance(0);
  expect(done).not.toHaveBeenCalled();
  await end(1);
  expect(done).toHaveBeenCalledTimes(1);

  // During a call: no overlap, and any number of refreshes share one call after it.
  void result.current.refresh();
  const later = vi.fn();
  const first = result.current.refresh();
  expect(result.current.refresh()).toBe(first);
  void first.then(later);
  expect(load).toHaveBeenCalledTimes(3);
  await end(2);
  expect(load).toHaveBeenCalledTimes(4);
  expect(later).not.toHaveBeenCalled();
  await end(3);
  expect(later).toHaveBeenCalledTimes(1);
});

test("a failed load rejects refresh and does not stop the polling", async () => {
  const load = vi.fn(() => Promise.reject(new Error("broken")));
  const { result } = renderHook(() => usePolling(load, 1000));
  await advance(0);

  await expect(result.current.refresh()).rejects.toThrow("broken");
  await advance(1000);
  expect(load).toHaveBeenCalledTimes(3);
});
