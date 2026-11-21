// Devices poll at least every 60 s. Works like firmware update or reload keep
// a device silent on purpose, so they get much longer limits.
export const MINUTE = 60 * 1000;
export const DEFAULT_LIMITS = { late: 3 * MINUTE, lost: 5 * MINUTE };
export const LONG_WORK_LIMITS = { late: 45 * MINUTE, lost: 60 * MINUTE };
const LONG_WORKS = ["IMAGE", "RELOAD"];

// dot colour per liveness state
export const LIVENESS_COLORS = {
  ok: "success.main",
  late: "warning.main",
  lost: "error.main",
};

export function parseTimestamp(value) {
  // the backend sends UTC without timezone suffix, so add Z when it is missing
  const trimmed = value.replace(/(\.\d{3})\d+/, "$1");
  const hasZone = /(Z|[+-]\d{2}:?\d{2})$/.test(trimmed);
  return new Date(hasZone ? trimmed : trimmed + "Z");
}

export function getLiveness(device, now) {
  /* returns "ok", "late" or "lost" depending on the age of last_seen */
  const limits = LONG_WORKS.includes(device.work)
    ? LONG_WORK_LIMITS
    : DEFAULT_LIMITS;
  const age = now - parseTimestamp(device.last_seen).getTime();

  if (age > limits.lost) return "lost";
  if (age > limits.late) return "late";
  return "ok";
}

export function formatAge(device, now) {
  const minutes = Math.floor(
    (now - parseTimestamp(device.last_seen).getTime()) / MINUTE,
  );
  if (minutes < 1) return "Last seen less than a minute ago";
  return `Last seen ${minutes} min ago`;
}
