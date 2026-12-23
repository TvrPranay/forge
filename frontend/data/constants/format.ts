export const inr = (amount: number) => `₹${new Intl.NumberFormat("en-IN").format(amount)}`;
export const longDate = (iso: string) => new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
export const eventDates = (start: string, end: string) => `${new Date(`${start}T00:00:00Z`).getUTCDate()}–${longDate(end)}`.toUpperCase();
export const time = (t: string | null) => (t ? t.slice(0, 5) : "");
/** Only web links are ever placed into an href or src. */
export const safeUrl = (url: unknown) => (typeof url === "string" && /^https?:\/\//i.test(url) ? url : "");
