/**
 * Format a number with thousands separators.
 */
export function formatNumber(value: number): string {
  return new Intl.NumberFormat("en-US").format(value);
}

/**
 * Format a coin balance with a "coin" suffix.
 */
export function formatCoins(amount: number): string {
  return `${formatNumber(amount)} coin${amount === 1 ? "" : "s"}`;
}

/**
 * Format a price in Uzbek so'm.
 */
export function formatSom(amount: number): string {
  return `${formatNumber(amount)} so'm`;
}

/**
 * Format a date relative to now (e.g. "2 hours ago").
 */
export function formatRelative(date: Date | string): string {
  const d = typeof date === "string" ? new Date(date) : date;
  const diffMs = Date.now() - d.getTime();
  const diffSec = Math.floor(diffMs / 1000);
  const diffMin = Math.floor(diffSec / 60);
  const diffHr = Math.floor(diffMin / 60);
  const diffDay = Math.floor(diffHr / 24);

  if (diffSec < 60) return "just now";
  if (diffMin < 60) return `${diffMin} min ago`;
  if (diffHr < 24) return `${diffHr} hr ago`;
  if (diffDay < 7) return `${diffDay} d ago`;
  return d.toLocaleDateString();
}

/**
 * Truncate long text.
 */
export function truncate(text: string, max = 80): string {
  if (text.length <= max) return text;
  return text.slice(0, max - 1) + "…";
}
