import * as React from "react";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";
import { useGetDeviceTypeQuery } from "../../../store/slices/apiSlice";
import Paper from "@mui/material/Paper";
import Box from "@mui/material/Box";
import { NETBOX_CONFIG, DEFAULT_CONFIG } from "../../../constants";
import { useSelector } from "react-redux";
import { Typography } from "@mui/material";
function ImageUpgradeDialog({
  onSendDefaultConfig,
  onYes,
  onCancel,
  clicked_option,
  open,
  device_obj,
  ...props
}) {
  const { data, isSuccess, isError } = useGetDeviceTypeQuery(
    device_obj?.model_type,
    {
      skip: !device_obj,
    },
  );
  console.log(data);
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
        Upgrade device image / firmware
      </DialogTitle>
      <DialogContent>
        <DialogContentText id="alert-dialog-description" sx={{ pb: 2 }}>
          The device will contact opnp4nb regularly and pickup the following
          settings to update the device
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
          {isSuccess && (
            <>
              <Typography variant="body1" sx={{ mb: 2 }}>
                The following values were determined:
              </Typography>
              <Box sx={{ display: "flex", flexDirection: "column", gap: 1.5 }}>
                {[
                  ["Device Type", data.device_type],
                  ["Custom Field", data.firmware_custom_field],
                  ["Platform", data.platform],
                  ["Image Filename", data.firmware_filename],
                  ["Image Source", data.image_server],
                  ["Image Destination", data.flash],
                ].map(([label, value]) => (
                  <Box
                    key={label}
                    sx={{ display: "flex", alignItems: "baseline", gap: 1 }}
                  >
                    <Typography
                      component="span"
                      variant="body2"
                      sx={{ color: "text.secondary", minWidth: 160 }}
                    >
                      {label}:
                    </Typography>
                    <Typography
                      component="span"
                      variant="body1"
                      sx={{ color: "success.dark" }}
                    >
                      {value}
                    </Typography>
                  </Box>
                ))}
              </Box>
            </>
          )}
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

export default ImageUpgradeDialog;
