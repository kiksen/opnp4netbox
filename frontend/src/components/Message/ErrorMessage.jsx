import { useIsAuthenticated, useMsal } from "@azure/msal-react";
import Alert from "@mui/material/Alert";
import { useTheme } from "@mui/material/styles";
import Typography from "@mui/material/Typography";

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
