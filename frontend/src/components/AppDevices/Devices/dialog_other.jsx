import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";

import {
  DELETE,
  DEVICEINFO,
  EXEC,
  GET_RUNNING,
  IMAGE,
  RELOAD,
  TOPOLOGY,
  WRITE_ERASE,
  WRITE_MEM,
} from "../../../constants";

function OtherDialog({
  onYes,
  onCancel,
  clicked_option,
  open,
  device_id,
  ...props
}) {
  // const { data, error, isError, isSuccess } = useGetDefaultConfigQuery({
  //   skip: !open,
  // });

  // console.log(
  //   "Clicked option: ",
  //   clicked_option,

  //   " open:",
  //   open
  // );

  let title = "";
  let description = "";
  if (clicked_option === DEVICEINFO) {
    title = "Prepare a job for the device to send its current information?";
    description =
      "Device will send its information like hostname, version or IP address and opnp4nb will update its database.";
  } else if (clicked_option === DELETE) {
    title = "Delete device from database?";
    description =
      "Device will be deleted from database. If the device contacts opnp4nb again it will be created in the database and also in netbox.";
  } else if (clicked_option === IMAGE) {
    title = "Prepare a job to update firmware?";
    description =
      "Your device will pick up an image update job. It will download and install the new image, but you will not get any feedback till it is done.";
  } else if (clicked_option === EXEC) {
    title = "Prepare a job to send 'show cdp' to device?";
    description =
      "Your device will pick up an show exec update job. The database will be updated after opnp4nb got the result.";
  } else if (clicked_option === TOPOLOGY) {
    title = "Prepare a job to get topology information from device?";
    description =
      "Your device will pick up a job to send its topology information.";
  } else if (clicked_option === RELOAD) {
    title = "Prepare a job to tell the device to reload itself?";
    description = "Your device will pick up an reload job.";
  } else if (clicked_option === WRITE_MEM) {
    title = "Prepare a job to write running-config to startup-config?";
    description =
      "Your device will pick up a job to save its running configuration to memory (write memory).";
  } else if (clicked_option === WRITE_ERASE) {
    title = "Prepare a job to ERASE the startup-config?";
    description =
      "Your device will pick up a job to erase its startup configuration (write erase). After the next reload the device starts with an empty configuration!";
  } else if (clicked_option === GET_RUNNING) {
    title = "Prepare a job to fetch the running configuration?";
    description =
      "Your device will pick up a job to send its current running configuration.";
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

export default OtherDialog;
