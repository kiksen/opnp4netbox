import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Checkbox from "@mui/material/Checkbox";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";
import FormControl from "@mui/material/FormControl";
import FormControlLabel from "@mui/material/FormControlLabel";
import FormLabel from "@mui/material/FormLabel";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Radio from "@mui/material/Radio";
import RadioGroup from "@mui/material/RadioGroup";
import Select from "@mui/material/Select";
import Stack from "@mui/material/Stack";
import Tooltip from "@mui/material/Tooltip";
import * as React from "react";

import { DEFAULT_CONFIG, NETBOX_CONFIG } from "../../../constants";
import {
  useGetConfigQuery,
  useGetConfigsQuery,
  useGetNetboxConfigQuery,
} from "../../../store/slices/apiSlice";

function DefaultConfigDialog({
  onSendDefaultConfig,
  onYes,
  onCancel,
  clicked_option,
  open,
  device_id,
  ...props
}) {
  const [applyTo, setApplyTo] = React.useState("running");
  const [reload, setReload] = React.useState(false);
  const [saveConfig, setSaveConfig] = React.useState(false);
  const [selectedConfigId, setSelectedConfigId] = React.useState("");
  const [defaultInterfaces, setDefaultInterfaces] = React.useState(false);

  React.useEffect(() => {
    if (open) {
      setApplyTo("running");
      setReload(false);
      setSaveConfig(false);
      setSelectedConfigId("");
      setDefaultInterfaces(false);
    }
  }, [open, clicked_option]);

  const skip_default_config = !open || clicked_option !== DEFAULT_CONFIG;
  const skip_netbox_config = !open || clicked_option !== NETBOX_CONFIG;

  // console.log("Skip default: ", skip_default_config);
  // console.log("Skip netbox: ", skip_netbox_config);

  const configs_data = useGetConfigsQuery(undefined, {
    skip: skip_default_config,
  });

  const selected_config_data = useGetConfigQuery(selectedConfigId, {
    skip: skip_default_config || !selectedConfigId,
  });

  const netbox_config_data = useGetNetboxConfigQuery(device_id, {
    skip: skip_netbox_config,
  });

  let config_lines = [];

  if (clicked_option === DEFAULT_CONFIG) {
    if (selected_config_data.isSuccess) {
      config_lines = selected_config_data.data.content
        .split("\n")
        .map((line, index) => <p key={index}>{line}</p>);
    } else {
      config_lines = [<p key="none">No config selected yet.</p>];
    }
  } else if (netbox_config_data.isSuccess && clicked_option === NETBOX_CONFIG) {
    config_lines = [];
    netbox_config_data.data.config.map((line, index) =>
      config_lines.push(<p key={index}>{line}</p>),
    );
  }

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
          : "Prepare configuration for pickup"}
      </DialogTitle>
      <DialogContent>
        <DialogContentText id="alert-dialog-description">
          The device will contact opnp4nb regularly. and pickup the following
          configuration:
        </DialogContentText>

        {clicked_option === DEFAULT_CONFIG && (
          <FormControl fullWidth size="small" sx={{ mb: 2 }}>
            <InputLabel id="app-config-select-label">Config</InputLabel>
            <Select
              labelId="app-config-select-label"
              label="Config"
              value={selectedConfigId}
              onChange={(e) => setSelectedConfigId(e.target.value)}
            >
              {(configs_data.data ?? []).map((c) => (
                <MenuItem key={c.id} value={c.id}>
                  {c.name}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        )}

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

        <Box
          sx={(theme) => ({
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 2,
            p: 2,
            mt: 2,
          })}
        >
          <FormControl>
            <FormLabel id="apply-to-label">Apply to</FormLabel>
            <RadioGroup
              row
              aria-labelledby="apply-to-label"
              value={applyTo}
              onChange={(e) => setApplyTo(e.target.value)}
            >
              <FormControlLabel
                value="running"
                control={<Radio />}
                label="running"
              />
              <FormControlLabel
                value="startup"
                control={<Radio />}
                label="startup"
              />
            </RadioGroup>
          </FormControl>
        </Box>
        <Box
          sx={(theme) => ({
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 2,
            p: 2,
            mt: 2,
          })}
        >
          <FormControlLabel
            control={
              <Checkbox
                checked={reload}
                onChange={(e) => setReload(e.target.checked)}
              />
            }
            label="Reload"
          />
          <FormControlLabel
            control={
              <Checkbox
                checked={saveConfig}
                disabled={!reload}
                onChange={(e) => setSaveConfig(e.target.checked)}
              />
            }
            label="Save config"
          />
        </Box>
        <Box
          sx={(theme) => ({
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 2,
            p: 2,
            mt: 2,
          })}
        >
          <Stack direction="row" alignItems="center" spacing={0.5}>
            <FormControlLabel
              control={
                <Checkbox
                  checked={defaultInterfaces}
                  onChange={(e) => setDefaultInterfaces(e.target.checked)}
                />
              }
              label="Default interfaces"
            />
            <Tooltip title="Insert a 'default interface X' line above every 'interface X' line in the config, resetting each interface to its factory state before the new config is applied.">
              <InfoOutlinedIcon fontSize="small" color="action" />
            </Tooltip>
          </Stack>
        </Box>
      </DialogContent>

      <DialogActions sx={{ pt: 2, pb: 2, pr: 5 }}>
        <Button
          disabled={clicked_option === DEFAULT_CONFIG && !selectedConfigId}
          onClick={() =>
            onYes(clicked_option, {
              apply_to: applyTo,
              reload,
              abort_on_syntax_fault: true,
              default_interfaces: defaultInterfaces,
              ...(reload ? { save_config: saveConfig } : {}),
              ...(clicked_option === DEFAULT_CONFIG
                ? { config_id: selectedConfigId }
                : {}),
            })
          }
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

export default DefaultConfigDialog;
