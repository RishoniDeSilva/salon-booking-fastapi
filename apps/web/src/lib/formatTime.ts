/** "2027-01-04T10:00:00+05:30" → "10:00", shown in the salon's time zone (not the server's or the browser's). */
export function formatTime(isoDateTime: string, timeZone: string): string {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(new Date(isoDateTime));
}
