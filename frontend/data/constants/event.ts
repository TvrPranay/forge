/** Confirmed facts from the blueprint. Anything marked "to be confirmed" there is deliberately absent. */
export const EVENT = {
  name: "FORGE 2027", edition: "Edition 01", poweredBy: "Teklozy",
  dates: { start: "2027-01-23", end: "2027-01-24" },
  durationHours: 24, format: "offline",
  feePerPersonInr: 400,
  teamSize: { min: 2, max: 5 },
  prizesInr: [25_000, 15_000, 10_000],
} as const;
