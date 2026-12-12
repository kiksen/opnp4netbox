import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";

import { DELETE, DEVICEINFO, RELOAD, TOPOLOGY } from "../../../constants";

function MultiActionDialog({
  onYes,
  onCancel,
  clicked_option,
  flow,
  open,
  count,
}) {
  // flow: the entry of GET /flows for the clicked option, used for all flows without own text
  let title = "";
  let description = "";
  // color of the confirm button: disruptive actions are not primary
  let color = "primary";
  if (clicked_option === DEVICEINFO) {
    title = `Prepare a job for ${count} device(s) to send their current information?`;
    description =
      "Each selected device will send its information like hostname, version or IP address and opnp4nb will update its database.";
  } else if (clicked_option === TOPOLOGY) {
    title = `Prepare a job to get topology information from ${count} device(s)?`;
    description =
      "Each selected device will pick up a job to send its topology information.";
  } else if (clicked_option === RELOAD) {
    title = `Reload ${count} device(s)?`;
    description =
      "Each selected device will pick up a reload job. A configuration that is not saved is lost.";
    color = "warning";
  } else if (clicked_option === DELETE) {
    title = `Delete ${count} device(s) from database?`;
    description =
      "Selected devices will be deleted from the database. If a device contacts opnp4nb again it will be created in the database and also in netbox.";
    color = "error";
  } else if (flow) {
    title = `${flow.label} on ${count} device(s)?`;
    description = flow.description;
  } else {
    title = `Some error occured! -> ${clicked_option} was clicked.`;
  }

  return (
    <Dialog
      open={open}
      onClose={onCancel}
      aria-labelledby="alert-dialog-title"
      aria-describedby="alert-dialog-description"
    >
      <DialogTitle id="alert-dialog-title">{title}</DialogTitle>
      <DialogContent>
        <DialogContentText id="alert-dialog-description">
          {description}
        </DialogContentText>
      </DialogContent>
      <DialogActions>
        <Button
          color={color}
          onClick={(e) => {
            e.stopPropagation();
            onYes(clicked_option);
          }}
        >
          Confirm
        </Button>
        <Button onClick={onCancel} autoFocus>
          Cancel
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default MultiActionDialog;
