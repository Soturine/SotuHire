import { describe, expect, it } from "vitest";

import { fillWeeks } from "./weeks";

const read = (rows: ReturnType<typeof fillWeeks>) =>
  rows.map((row) => `${row.start.toISOString().slice(0, 10)}:${row.count}`);

describe("fillWeeks", () => {
  it("shows a week without applications as zero", () => {
    expect(
      read(
        fillWeeks([
          { week: "2026-W23", count: 3 },
          { week: "2026-W21", count: 1 },
        ]),
      ),
    ).toEqual(["2026-05-18:1", "2026-05-25:0", "2026-06-01:3"]);
  });

  it("crosses the year on ISO weeks", () => {
    expect(
      read(
        fillWeeks([
          { week: "2026-W53", count: 2 },
          { week: "2027-W01", count: 1 },
        ]),
      ),
    ).toEqual(["2026-12-28:2", "2027-01-04:1"]);
  });

  it("keeps the newest weeks and ignores what is not a week", () => {
    const rows = fillWeeks(
      [
        { week: "2026-W01", count: 9 },
        { week: "2026-W30", count: 1 },
        { week: "?", count: 4 },
      ],
      4,
    );
    expect(rows).toHaveLength(4);
    expect(rows.at(-1)?.count).toBe(1);
    expect(fillWeeks([])).toEqual([]);
  });
});
