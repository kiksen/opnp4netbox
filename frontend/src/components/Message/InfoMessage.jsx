import Alert from "@mui/material/Alert";
import Typography from "@mui/material/Typography";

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
