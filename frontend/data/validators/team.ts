import { EVENT } from "@data/constants/event";

export const isValidTeamSize = (n: number) => Number.isInteger(n) && n >= EVENT.teamSize.min && n <= EVENT.teamSize.max;

/** For display only. The backend calculates the amount actually charged. */
export function teamFeeInr(members: number): number {
  if (!isValidTeamSize(members)) throw new RangeError("Teams have 2 to 5 members");
  return members * EVENT.feePerPersonInr;
}
