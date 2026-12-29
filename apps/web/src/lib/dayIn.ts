/**
 * The calendar day of `at` in `timeZone`, as "YYYY-MM-DD". Without `at`, it is today.
 * new Date().toISOString().slice(0, 10) would give the UTC day instead, which is wrong
 * in Colombo between 00:00 and 05:30.
 */
export function dayIn(timeZone: string, at: Date = new Date()): string {
  // The en-CA locale writes dates as YYYY-MM-DD.
  return new Intl.DateTimeFormat("en-CA", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(at);
}
