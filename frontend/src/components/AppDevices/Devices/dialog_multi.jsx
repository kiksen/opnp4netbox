import * as React from "react";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";
import { DEVICEINFO, TOPOLOGY, DELETE } from "../../../constants";

function MultiActionDialog({ onYes, onCancel, clicked_option, open, count }) {
  let title = "";
  let description = "";
  if (clicked_option === DEVICEINFO) {
    title = `Prepare a job for ${count} device(s) to send their current information?`;
    description =
      "Each selected device will send its information like hostname, version or IP address and opnp4nb will update its database.";
  } else if (clicked_option === TOPOLOGY) {
    title = `Prepare a job to get topology information from ${count} device(s)?`;
    description =
      "Each selected device will pick up a job to send its topology information.";
  } else if (clicked_option === DELETE) {
    title = `Delete ${count} device(s) from database?`;
    description =
      "Selected devices will be deleted from the database. If a device contacts opnp4nb again it will be created in the database and also in netbox.";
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
          onClick={(e) => {
            e.stopPropagation();
            onYes(clicked_option);
          }}
        >
          Yes!
        </Button>
        <Button onClick={onCancel} autoFocus>
          Cancel
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default MultiActionDialog;
