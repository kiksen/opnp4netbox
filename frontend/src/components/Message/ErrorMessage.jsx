import { useIsAuthenticated, useMsal } from "@azure/msal-react";
import Alert from "@mui/material/Alert";
import { useTheme } from "@mui/material/styles";
import Typography from "@mui/material/Typography";

function ErrorMessage({ error }) {
  const theme = useTheme();
  const { instance, accounts } = useMsal();
  const isAuthenticated = useIsAuthenticated();

  if (error?.status === 403)
    return (
      <Alert variant="outlined" severity="warning">
        You don&apos;t have permission to view this. Ask an administrator if you
        need access.
      </Alert>
    );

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
