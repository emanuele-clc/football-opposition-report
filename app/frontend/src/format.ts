/* Rounds numbers the same way as the report sheets (percentages, intervals, "3rd highest of 10"). */
export const pc = (x: number) => (x > 0 && x < 0.01 ? `${(100 * x).toFixed(1)}%` : `${Math.round(100 * x)}%`);
export const n1 = (x: number) => x.toFixed(1);
export const fmt = (x: number, unit: "pct" | "num" | "num2") =>
  unit === "pct" ? pc(x) : unit === "num2" ? x.toFixed(2) : n1(x);
export const ciText = (c: [number, number] | null | undefined, unit: "pct" | "num" | "num2") =>
  c ? (unit === "pct" ? `${Math.round(100 * c[0])}–${Math.round(100 * c[1])}%` : `${n1(c[0])}–${n1(c[1])}`) : "";
export const ordinal = (n: number) => {
  const s = ["th", "st", "nd", "rd"],
    v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
};
/* Rank in words: "highest of 10", "3rd highest of 10", "lowest of 10". */
export const place = (r: number, of: number) => {
  if (r === 1) return `highest of ${of}`;
  if (r === of) return `lowest of ${of}`;
  // the lower half reads from the bottom: "2nd lowest of 11", not "10th highest of 11"
  return r <= (of + 1) / 2 ? `${ordinal(r)} highest of ${of}` : `${ordinal(of - r + 1)} lowest of ${of}`;
};
export const clock = (m: number, s: number) => `${m}:${String(s).padStart(2, "0")}`;
