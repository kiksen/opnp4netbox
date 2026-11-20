import Alert from "@mui/material/Alert";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";

import { useGetStackPrioPreviewQuery } from "../../../store/slices/apiSlice";

// Shows the current and target priority and the commands of the flow STACK_PRIO
// before it is started. Yes is only possible if the flow would change something.
function StackPrioDialog({
  onYes,
  onCancel,
  clicked_option,
  open,
  device_obj,
}) {
  const { data, isLoading, isError, error } = useGetStackPrioPreviewQuery(
    device_obj?.id,
    { skip: !open || !device_obj },
  );

  const has_changes = !!data && !data.problem && data.changes.length > 0;

  return (
    <Dialog
      open={open}
      onClose={onCancel}
      aria-labelledby="alert-dialog-title"
      aria-describedby="alert-dialog-description"
      fullWidth
      maxWidth="sm"
    >
      <DialogTitle id="alert-dialog-title">Set stack priority?</DialogTitle>
      <DialogContent>
        <DialogContentText id="alert-dialog-description" sx={{ pb: 2 }}>
          The stack priorities of your device are set to the values of the
          virtual chassis in netbox. This is based on the last device
          information, the final plan is made when the device answers.
        </DialogContentText>

        {isLoading && <CircularProgress size={24} />}

        {isError && (
          <Alert severity="error">
            {error?.data?.detail?.message ?? "Could not load the preview!"}
          </Alert>
        )}

        {data?.problem && (
          <Alert severity="warning">
            Nothing will be changed: {data.problem}
          </Alert>
        )}

        {data && !data.problem && data.changes.length === 0 && (
          <Alert severity="info">Stack already matches netbox.</Alert>
        )}

        {has_changes && (
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Switch</TableCell>
                <TableCell>Current</TableCell>
                <TableCell>Target</TableCell>
                <TableCell>Command</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {data.changes.map((change) => (
                <TableRow key={change.switch}>
                  <TableCell>{change.switch}</TableCell>
                  <TableCell>{change.current}</TableCell>
                  <TableCell>{change.target}</TableCell>
                  <TableCell sx={{ fontFamily: "monospace" }}>
                    {change.command}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </DialogContent>
      <DialogActions>
        <Button
          disabled={!has_changes}
          onClick={(e) => {
            e.stopPropagation();
            onYes(clicked_option);
          }}
        >
          Apply!
        </Button>
        <Button onClick={onCancel} autoFocus>
          Cancel
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default StackPrioDialog;
