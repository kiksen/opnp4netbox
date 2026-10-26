export const isSecure = (protocol) =>
  (protocol || "").toLowerCase() === "https";

export const formatServer = (profile) => {
  if (!profile?.server_address) return "-";
  return profile.port
    ? `${profile.server_address}:${profile.port}`
    : profile.server_address;
};
