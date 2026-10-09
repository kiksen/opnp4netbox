// remembers the last chosen site across page loads. localStorage may be
// blocked (private mode, site data cleared) - then we simply don't remember.
const KEY = "opnp4netbox.lastSiteId";

export const loadLastSiteId = () => {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
};

export const saveLastSiteId = (id) => {
  try {
    localStorage.setItem(KEY, String(id));
  } catch {
    // ignore
  }
};
