import * as React from "react";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";
import {
  useGetNetboxConfigQuery,
  useGetDefaultConfigQuery,
} from "../../../store/slices/apiSlice";
import Paper from "@mui/material/Paper";
import { NETBOX_CONFIG, DEFAULT_CONFIG } from "../../../constants";

function DefaultConfigDialog({
  onSendDefaultConfig,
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

  const skip_default_config = !open || clicked_option !== DEFAULT_CONFIG;
  const skip_netbox_config = !open || clicked_option !== NETBOX_CONFIG;

  // console.log("Skip default: ", skip_default_config);
  // console.log("Skip netbox: ", skip_netbox_config);

  const default_config_data = useGetDefaultConfigQuery(undefined, {
    skip: skip_default_config,
  });

  const netbox_config_data = useGetNetboxConfigQuery(device_id, {
    skip: skip_netbox_config,
  });

  // console.log(
  //   "Clicked option: ",
  //   clicked_option,
  //   " (",
  //   NETBOX_CONFIG,
  //   "/",
  //   DEFAULT_CONFIG,
  //   ") (open:",
  //   open,
  //   ") \n",
  //   "skip default: ",
  //   skip_default_config,
  //   " skip netbox: ",
  //   skip_netbox_config
  // );
  // console.log(netbox_config_data);
  // console.log(default_config_data);

  let config_lines = [];

  if (default_config_data.isSuccess && clicked_option === DEFAULT_CONFIG) {
    console.log("default hier");
    config_lines = [];
    default_config_data.data.config.map((line, index) =>
      config_lines.push(<p key={index}>{line}</p>),
    );
  } else if (netbox_config_data.isSuccess && clicked_option === NETBOX_CONFIG) {
    console.log("netbox hier");
    config_lines = [];
    netbox_config_data.data.config.map((line, index) =>
      config_lines.push(<p key={index}>{line}</p>),
    );
  } else {
    <>No config loaded.</>;
  }

  // {default_config_data.isSuccess
  //   ? default_config_data.data.config.map((line, index) => (
  //       <p key={index}>{line}</p>
  //     ))
  //   : ""}

  return (
    <Dialog
      open={open}
      onClose={onCancel}
      aria-labelledby="alert-dialog-title"
      aria-describedby="alert-dialog-description"
      fullWidth
      maxWidth="md"
      slotProps={{
        paper: {
          sx: {
            height: "80vh", // Höhe des Dialogs
            minHeight: "600px",
          },
        },
      }}
    >
      <DialogTitle id="alert-dialog-title">
        {clicked_option === NETBOX_CONFIG
          ? "Prepare netbox rendered configuration for pickup"
          : "Prepare default configuration for pickup"}
      </DialogTitle>
      <DialogContent>
        <DialogContentText id="alert-dialog-description">
          The device will contact opnp4nb regularly. and pickup the following
          configuration:
        </DialogContentText>
        <Paper
          elevation={2}
          sx={{
            //maxHeight: "200px",
            overflow: "auto",
            flexGrow: 1,
            p: 1,
            fontFamily: "monospace",
            fontSize: "0.875rem",
            whiteSpace: "pre",
          }}
        >
          {config_lines}
        </Paper>
      </DialogContent>
      <DialogActions sx={{ pt: 2, pb: 2, pr: 5 }}>
        <Button onClick={() => onYes(clicked_option)}>Yes!</Button>
        <Button onClick={onCancel} autoFocus>
          Cancel
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export { DefaultConfigDialog };
