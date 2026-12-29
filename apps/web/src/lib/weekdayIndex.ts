/** "2027-01-04" → 0. Monday is 0 and Sunday is 6, the same numbers the API uses. */
export function weekdayIndex(day: string): number {
  // getUTCDay() counts from Sunday = 0, so shift it to start at Monday.
  return (new Date(`${day}T00:00:00Z`).getUTCDay() + 6) % 7;
}
