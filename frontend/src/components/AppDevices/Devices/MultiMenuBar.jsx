import AccountTreeIcon from "@mui/icons-material/AccountTree";
import DeleteSweepIcon from "@mui/icons-material/DeleteSweep";
import InfoIcon from "@mui/icons-material/Info";
import RestartAltIcon from "@mui/icons-material/RestartAlt";
import SaveIcon from "@mui/icons-material/Save";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Divider from "@mui/material/Divider";
import { alpha } from "@mui/material/styles";
import Toolbar from "@mui/material/Toolbar";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useState } from "react";

import {
  DELETE,
  DEVICEINFO,
  RELOAD,
  TOPOLOGY,
  WRITE_MEM,
} from "../../../constants.js";
import {
  useDeleteDevicesMutation,
  useGetFlowsQuery,
  useSetDevicesFlowMutation,
} from "../../../store/slices/apiSlice.jsx";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar.jsx";
import MultiActionDialog from "./dialog_multi.jsx";

// Flow actions in display order, grouped by risk (groups are separated by a divider).
// A flow is only offered if GET /flows lists it, i.e. the user may start it.
const flowGroups = [
  [
    { label: "Info", value: DEVICEINFO, icon: <InfoIcon /> },
    { label: "Topology", value: TOPOLOGY, icon: <AccountTreeIcon /> },
  ],
  [
    { label: "Save config", value: WRITE_MEM, icon: <SaveIcon /> },
    { label: "Reload", value: RELOAD, icon: <RestartAltIcon /> },
  ],
];

const deleteOption = {
  label: "Delete",
  value: DELETE,
  icon: <DeleteSweepIcon />,
  color: "error",
};

const ActionButton = ({ option, onClick }) => (
  <Tooltip title={option.label}>
    <span>
      <Button
        startIcon={option.icon}
        color={option.color}
        aria-label={option.label}
        onClick={() => onClick(option.value)}
        sx={{
          // below lg only the icon is shown, the label is in the tooltip
          minWidth: 0,
          "& .MuiButton-startIcon": { m: { xs: 0, lg: "0 8px 0 -4px" } },
        }}
      >
        <Box component="span" sx={{ display: { xs: "none", lg: "inline" } }}>
          {option.label}
        </Box>
      </Button>
    </span>
  </Tooltip>
);

const MultiMenuBar = ({ selectedDevices, totalCount, onDone }) => {
  /* Bar on top of the device table, part of the table card.
     Without selection it shows a hint, with selection the actions for the selected
     devices: flows are started on every selected device, Delete removes them. */

  const [setDevicesFlow, result_setDevicesFlow] = useSetDevicesFlowMutation();
  const [deleteDevices, result_deleteDevices] = useDeleteDevicesMutation();
  const { data: flows = [] } = useGetFlowsQuery();

  const [openDialog, setOpenDialog] = useState(false);
  const [clickedOption, setClickedOption] = useState(null);
  const [snackbarOpen, setSnackbarOpen] = useState(false);
  // tracks which of the two mutations below was triggered last, so the
  // snackbar reports the result of that one instead of a stale earlier call
  const [lastAction, setLastAction] = useState(null);

  const count = selectedDevices.length;
  const has_selection = count > 0;
  const ids = selectedDevices.map((device) => device.id);

  const handleOptionClick = (option) => {
    setClickedOption(option);
    setOpenDialog(true);
  };

  const handleCancel = () => {
    setOpenDialog(false);
    setClickedOption(null);
  };

  const handleYes = async (option) => {
    setOpenDialog(false);

    if (option === DELETE) {
      setLastAction("delete");
      await deleteDevices(ids);
    } else {
      setLastAction("work");
      await setDevicesFlow({ flow: option, ids });
    }

    setSnackbarOpen(true);

    setClickedOption(null);
    onDone?.();
  };

  const handleCloseSnackbar = () => {
    setSnackbarOpen(false);
  };

  // report the result of whichever bulk mutation was triggered last
  const last_result =
    lastAction === "delete" ? result_deleteDevices : result_setDevicesFlow;

  const flowByName = (name) => flows.find((flow) => flow.name === name);

  // the actions the user may start; empty groups are dropped together with their divider
  const groups = flowGroups
    .map((group) => group.filter((option) => flowByName(option.value)))
    .filter((group) => group.length > 0);

  return (
    <>
      <Toolbar
        disableGutters
        variant="dense"
        sx={(theme) => ({
          gap: 1,
          px: 2,
          height: 48,
          boxSizing: "border-box",
          position: "sticky",
          top: 0,
          zIndex: 2,
          borderBottom: 1,
          borderColor: "divider",
          // opaque, so the table does not shine through; the tint shows the mode
          backgroundColor: "background.default",
          backgroundImage: has_selection
            ? `linear-gradient(${alpha(theme.palette.primary.main, 0.1)}, ${alpha(theme.palette.primary.main, 0.1)})`
            : `linear-gradient(${theme.palette.action.hover}, ${theme.palette.action.hover})`,
        })}
      >
        <Typography
          sx={{ flex: "1 1 auto", minWidth: 0 }}
          color={has_selection ? "primary" : "text.secondary"}
          noWrap
        >
          {has_selection
            ? `${count} selected`
            : `${totalCount} devices - select rows to run actions`}
        </Typography>

        {has_selection && (
          <>
            {groups.map((group, index) => (
              <Box key={index} sx={{ display: "flex", alignItems: "center" }}>
                {index > 0 && (
                  <Divider
                    orientation="vertical"
                    flexItem
                    sx={{ mx: 1, my: 1 }}
                  />
                )}
                {group.map((option) => (
                  <ActionButton
                    key={option.value}
                    option={option}
                    onClick={handleOptionClick}
                  />
                ))}
              </Box>
            ))}
            {/* Delete is kept apart from the other actions */}
            <Divider orientation="vertical" flexItem sx={{ mx: 1, my: 1 }} />
            <ActionButton option={deleteOption} onClick={handleOptionClick} />
          </>
        )}
      </Toolbar>

      <MultiActionDialog
        open={openDialog}
        onYes={handleYes}
        onCancel={handleCancel}
        clicked_option={clickedOption}
        flow={flowByName(clickedOption)}
        count={count}
      />

      <MutationSnackbar
        open={snackbarOpen}
        mutation_result={last_result}
        success_message="Success"
        error_message={
          last_result.error?.data?.detail?.message ?? "Unknown error!"
        }
        severity={last_result.isError ? "error" : "success"}
        onClose={handleCloseSnackbar}
      />
    </>
  );
};

export default MultiMenuBar;
