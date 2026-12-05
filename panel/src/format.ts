/** `m:ss` under an hour, `h:mm:ss` from one hour, `-` when there is no duration. */
export function formatDuration(seconds: number | null): string {
  if (seconds === null) return "-";
  const two = (value: number) => String(value).padStart(2, "0");
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = two(seconds % 60);
  return hours > 0 ? `${hours}:${two(minutes)}:${rest}` : `${minutes}:${rest}`;
}
