import { useCallback, useEffect, useRef } from "react";

/**
 * Calls `load` at start and every `intervalMs`, one call at a time. A tick during a call is skipped; a `refresh`
 * during a call runs one more after it, because the running one may have read old data.
 */
export function usePolling(load: () => Promise<void>, intervalMs: number) {
  const latest = useRef(load);
  latest.current = load;
  const running = useRef<Promise<void> | null>(null);
  const queued = useRef<Promise<void> | null>(null);

  const refresh = useCallback(function refresh(): Promise<void> {
    if (!running.current) {
      running.current = latest.current().finally(() => {
        running.current = null;
      });
      return running.current;
    }
    queued.current ??= running.current
      .catch(() => {}) // its own caller gets the failure
      .then(() => {
        queued.current = null;
        return refresh();
      });
    return queued.current;
  }, []);

  useEffect(() => {
    const tick = () => {
      if (!running.current) refresh().catch(() => {}); // `load` reports its own errors; the next tick tries again
    };
    tick();
    const timer = setInterval(tick, intervalMs);
    return () => clearInterval(timer);
  }, [refresh, intervalMs]);

  return { refresh };
}
