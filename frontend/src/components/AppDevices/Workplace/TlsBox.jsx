import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";

import { formatServer, isSecure } from "./infoBoxStyle";

const TlsBox = ({ deviceinfo }) => {
  const profiles = deviceinfo?.profile_info ?? [];
  const active = profiles.find(
    (p) => p.profile_name === deviceinfo?.this_profile,
  );
  const protocol = active?.protocol;

  let text = "Unknown";
  if (protocol) {
    text = isSecure(protocol)
      ? "TLS/SSL: encrypted (HTTPS)"
      : "No TLS: unencrypted (HTTP)";
    text += ` - ${formatServer(active)}`;
  }

  return (
    <>
      <Typography variant="h6" sx={{ pt: 2 }}>
        TLS/SSL:
      </Typography>
      <Paper elevation={3} sx={{ p: 1 }}>
        {text}
      </Paper>
    </>
  );
};

export default TlsBox;
