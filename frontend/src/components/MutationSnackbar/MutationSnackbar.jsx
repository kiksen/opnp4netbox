import Alert from "@mui/material/Alert";
import Snackbar from "@mui/material/Snackbar";

const MutationSnackbar = ({
  open,
  mutation_result,
  success_message,
  error_message,
  severity,
  onClose,
}) => {
  /* muss einen gültigen Wert haben, welcher ist egal damit es kein Problem beim rendern von Select gibt,
  ursprünglich war hier userObj.role.role, aber das ist zu dem Zeitpunkt nicht sicher geladen */
  //console.log(error_message);
  return (
    <Snackbar
      open={open}
      anchorOrigin={{ horizontal: "center", vertical: "bottom" }}
      autoHideDuration={3000}
      onClose={onClose}
      //message="Note archived"
      //action={action}
    >
      <Alert
        onClose={onClose}
        //severity={mutation_result.isError ? "error" : "success"}
        severity={severity}
        variant="filled"
        sx={{ width: "100%" }}
      >
        {mutation_result?.isError
          ? error_message
          : mutation_result?.isSuccess
            ? `${success_message}`
            : "unknown error"}
        {/* {isError ? "Fehler beim Speichern" : "Erfolgreich gespeichert"} */}
      </Alert>
    </Snackbar>
  );
};

export default MutationSnackbar;
