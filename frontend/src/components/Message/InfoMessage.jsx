import Typography from "@mui/material/Typography";

import Box from "@mui/material/Box";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import { useEffect } from "react";
import Alert from "@mui/material/Alert";

function InfoMessage({ message, severity }) {
  // severity: error, info, success, warning

  return (
    <>
      <Alert variant="outlined" severity={severity}>
        <Typography component="pre" sx={{ whiteSpace: "pre-wrap" }}>
          {message}
        </Typography>
      </Alert>
    </>
  );
}

export default InfoMessage;
