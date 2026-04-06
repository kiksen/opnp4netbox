import Typography from "@mui/material/Typography";

import Box from "@mui/material/Box";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import { useEffect } from "react";
import Alert from "@mui/material/Alert";

function ErrorMessage({ error }) {
  const theme = useTheme();
  const { instance, accounts } = useMsal();
  const isAuthenticated = useIsAuthenticated();

  const data = error.data ? JSON.stringify(error.data, null, 4) : "No data";

  return (
    <>
      <Alert variant="outlined" severity="error">
        <Typography>
          Status Code: {error?.status ? error.status : "No status code found!"}
        </Typography>
        <Typography component="pre" sx={{ whiteSpace: "pre-wrap" }}>
          {data}
        </Typography>{" "}
      </Alert>{" "}
    </>
  );
}

export default ErrorMessage;
