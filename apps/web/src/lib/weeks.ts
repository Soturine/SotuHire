const DAY = 86_400_000;

function mondayOf(isoWeek: string): number | null {
  const match = /^(\d{4})-W(\d{2})$/.exec(isoWeek);
  if (!match) return null;
  // 4 January is always in week 1
  const fourth = Date.UTC(Number(match[1]), 0, 4);
  const weekday = (new Date(fourth).getUTCDay() + 6) % 7;
  return fourth - weekday * DAY + (Number(match[2]) - 1) * 7 * DAY;
}

/**
 * The last weeks with counts, including the ones with none: the API lists only the weeks that have
 * applications, and skipping the others would draw a pause as if it had not happened.
 */
export function fillWeeks(weeks: { week: string; count: number }[], most = 12) {
  const known = weeks
    .map(({ week, count }) => ({ start: mondayOf(week), count }))
    .filter((row): row is { start: number; count: number } => row.start !== null)
    .sort((a, b) => a.start - b.start);
  if (!known.length) return [];
  const counts = new Map(known.map((row) => [row.start, row.count]));
  const last = known.at(-1)!.start;
  const first = Math.max(known[0]!.start, last - (most - 1) * 7 * DAY);
  const filled = [];
  for (let start = first; start <= last; start += 7 * DAY)
    filled.push({ start: new Date(start), count: counts.get(start) ?? 0 });
  return filled;
}
