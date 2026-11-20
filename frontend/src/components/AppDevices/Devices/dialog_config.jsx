import { EditorView } from "@codemirror/view";
import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import Alert from "@mui/material/Alert";
import AlertTitle from "@mui/material/AlertTitle";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Checkbox from "@mui/material/Checkbox";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import DialogTitle from "@mui/material/DialogTitle";
import Divider from "@mui/material/Divider";
import FormControl from "@mui/material/FormControl";
import FormControlLabel from "@mui/material/FormControlLabel";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import Radio from "@mui/material/Radio";
import RadioGroup from "@mui/material/RadioGroup";
import Select from "@mui/material/Select";
import Stack from "@mui/material/Stack";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import CodeMirror from "@uiw/react-codemirror";
import * as React from "react";

import { DEFAULT_CONFIG, NETBOX_CONFIG } from "../../../constants";
import {
  useGetConfigQuery,
  useGetConfigsQuery,
  useGetNetboxConfigQuery,
} from "../../../store/slices/apiSlice";
import { cisco } from "../../AppConfigs/Editor/ciscoLanguage";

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

  // reset the form on every way out, so the dialog always opens with the defaults
  const resetForm = () => {
    setApplyTo("running");
    setReload(false);
    setSaveConfig(false);
    setSelectedConfigId("");
    setDefaultInterfaces(false);
  };

  const handleCancel = () => {
    resetForm();
    onCancel();
  };

  const handleYes = (parameters) => {
    resetForm();
    onYes(clicked_option, parameters);
  };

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

  const isNetbox = clicked_option === NETBOX_CONFIG;
  const netboxLoading = isNetbox && netbox_config_data.isFetching;
  const netboxError = isNetbox && netbox_config_data.isError;
  const netboxErrorText =
    netbox_config_data.error?.data?.detail?.message ??
    netbox_config_data.error?.error ?? // RTK: FETCH_ERROR / TIMEOUT
    "Unknown error";

  let config_text = "";

  if (clicked_option === DEFAULT_CONFIG) {
    config_text = selected_config_data.isSuccess
      ? selected_config_data.data.content
      : "No config selected yet.";
  } else if (netboxLoading) {
    config_text = "Loading configuration from NetBox…";
  } else if (netbox_config_data.isSuccess && isNetbox) {
    config_text = netbox_config_data.data.config.join("\n");
  }

  return (
    <Dialog
      open={open}
      onClose={handleCancel}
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
      <DialogContent
        sx={{
          display: "flex",
          flexDirection: "column",
          minHeight: 0,
          height: "100%",
        }}
      >
        <DialogContentText id="alert-dialog-description" sx={{ flexShrink: 0 }}>
          The device will contact opnp4nb regularly. and pickup the following
          configuration:
        </DialogContentText>

        {clicked_option === DEFAULT_CONFIG && (
          <FormControl fullWidth size="small" sx={{ mb: 2, flexShrink: 0 }}>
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

        <Box
          sx={(theme) => ({
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 2,
            p: 2,
            mb: 2,
            flexShrink: 0,
          })}
        >
          <Stack
            direction={{ xs: "column", sm: "row" }}
            flexWrap="wrap"
            spacing={2}
            divider={
              <Divider
                orientation="vertical"
                flexItem
                sx={{ display: { xs: "none", sm: "block" } }}
              />
            }
            alignItems={{ xs: "flex-start", sm: "center" }}
          >
            <Stack direction="row" alignItems="center" spacing={1}>
              <Typography
                id="apply-to-label"
                variant="body2"
                color="text.secondary"
              >
                Apply to
              </Typography>
              <RadioGroup
                row
                aria-labelledby="apply-to-label"
                value={applyTo}
                onChange={(e) => setApplyTo(e.target.value)}
                sx={{ flexWrap: "nowrap" }}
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
            </Stack>

            <Stack direction="row">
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
            </Stack>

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
          </Stack>
        </Box>

        {netboxError && (
          <Alert
            severity="error"
            sx={{ mb: 2, flexShrink: 0 }}
            action={
              <Button
                color="inherit"
                size="small"
                onClick={netbox_config_data.refetch}
              >
                Retry
              </Button>
            }
          >
            <AlertTitle>NetBox configuration could not be loaded</AlertTitle>
            {netboxErrorText}
          </Alert>
        )}

        <Box
          sx={{
            display: "flex",
            flexDirection: "column",
            flex: 1,
            minHeight: 0,
          }}
        >
          <Typography variant="caption" color="text.secondary" sx={{ mb: 0.5 }}>
            Configuration preview
          </Typography>
          <Box
            sx={(theme) => ({
              flex: 1,
              minHeight: 0,
              overflow: "auto",
              border: "1px solid",
              borderColor: theme.palette.divider,
              borderRadius: 2,
            })}
          >
            <CodeMirror
              value={config_text}
              height="100%"
              editable={false}
              extensions={[cisco(), EditorView.lineWrapping]}
              basicSetup={{
                lineNumbers: true,
                foldGutter: false,
                highlightActiveLine: false,
              }}
            />
          </Box>
        </Box>
      </DialogContent>

      <DialogActions sx={{ pt: 2, pb: 2, pr: 5 }}>
        <Button
          disabled={
            (clicked_option === DEFAULT_CONFIG && !selectedConfigId) ||
            netboxLoading ||
            netboxError
          }
          onClick={() =>
            handleYes({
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
          Apply!
        </Button>
        <Button onClick={handleCancel} autoFocus>
          Cancel
        </Button>
      </DialogActions>
    </Dialog>
  );
}

export default DefaultConfigDialog;
