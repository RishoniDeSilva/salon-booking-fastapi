const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

/** 0 → "Monday" … 6 → "Sunday", the same numbers the API uses. */
export function weekdayName(index: number): string {
  return WEEKDAYS[index] ?? `day ${index}`;
}
