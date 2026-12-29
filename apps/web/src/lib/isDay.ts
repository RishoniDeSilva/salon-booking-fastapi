/** True for a "YYYY-MM-DD" text, so a typo in ?day= in the URL can't reach the API. */
export function isDay(value: unknown): value is string {
  return typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value);
}
