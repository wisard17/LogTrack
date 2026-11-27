// Only an explicit false disables the institution restriction.
export const requireUnsratEmail =
  import.meta.env.REQUIRE_UNSRAT_EMAIL?.trim().toLowerCase() !== 'false';

export function isAllowedEmail(email: string | null | undefined): boolean {
  if (!email) return false;
  const normalized = email.toLowerCase();
  return !requireUnsratEmail || normalized.endsWith('@unsrat.ac.id') ||
    normalized.endsWith('.unsrat.ac.id');
}
