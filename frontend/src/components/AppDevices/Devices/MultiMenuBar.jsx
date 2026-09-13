import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import Button from "@mui/material/Button";

import InfoIcon from "@mui/icons-material/Info";
import AccountTreeIcon from "@mui/icons-material/AccountTree";
import DeleteSweepIcon from "@mui/icons-material/DeleteSweep";

import { useEffect, useState } from "react";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar.jsx";
import MultiActionDialog from "./dialog_multi.jsx";
import {
  useSetDevicesWorkMutation,
  useDeleteDevicesMutation,
} from "../../../store/slices/apiSlice.jsx";
import { DEVICEINFO, TOPOLOGY, DELETE } from "../../../constants.js";

const options = [
  { label: "Info", value: DEVICEINFO, icon: <InfoIcon /> },
  { label: "Topology", value: TOPOLOGY, icon: <AccountTreeIcon /> },
  { label: "Delete", value: DELETE, icon: <DeleteSweepIcon />, color: "error" },
];

const MultiMenuBar = ({ selected, onDone }) => {
  /* Toolbar shown above the device table once one or more rows are selected.
     Info/Topology set the matching work on every selected device, Delete removes them. */

  const [setDevicesWork, result_setDevicesWork] = useSetDevicesWorkMutation();
  const [deleteDevices, result_deleteDevices] = useDeleteDevicesMutation();

  const [openDialog, setOpenDialog] = useState(false);
  const [clickedOption, setClickedOption] = useState(null);
  const [snackbarOpen, setSnackbarOpen] = useState(false);
  // tracks which of the two mutations below was triggered last, so the
  // snackbar reports the result of that one instead of a stale earlier call
  const [lastAction, setLastAction] = useState(null);

  useEffect(() => {
    if (result_setDevicesWork.status !== "uninitialized") {
      setSnackbarOpen(true);
    }
  }, [result_setDevicesWork.isError, result_setDevicesWork.isSuccess]);

  useEffect(() => {
    if (result_deleteDevices.status !== "uninitialized") {
      setSnackbarOpen(true);
    }
  }, [result_deleteDevices.isError, result_deleteDevices.isSuccess]);

  const has_selection = !!selected && selected.length > 0;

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

    if (option === DEVICEINFO || option === TOPOLOGY) {
      setLastAction("work");
      await setDevicesWork(
        selected.map((id) => ({ id, parameters: { work: option } })),
      );
    } else if (option === DELETE) {
      setLastAction("delete");
      await deleteDevices(selected);
    }

    setClickedOption(null);
    onDone?.();
  };

  const handleCloseSnackbar = () => {
    setSnackbarOpen(false);
  };

  // report the result of whichever bulk mutation was triggered last
  const last_result =
    lastAction === "delete" ? result_deleteDevices : result_setDevicesWork;

  return (
    <>
      <Toolbar
        disableGutters
        variant="dense"
        sx={{
          gap: 1,
          position: "sticky",
          top: 0,
          zIndex: 2,
          // muss hier angegeben werden obwohl es default ist, sonst scheint die Tabelle durch
          backgroundColor: "background.default",
        }}
      >
        <Typography
          sx={{ pl: 2, flex: "1 1 auto" }}
          color={selected?.length == 0 ? "textDisabled" : "primary"}
        >
          {selected?.length ?? 0} selected
        </Typography>
        {options.map((option) => (
          <Button
            key={option.value}
            startIcon={option.icon}
            color={option.color}
            disabled={!has_selection}
            onClick={() => handleOptionClick(option.value)}
          >
            {option.label}
          </Button>
        ))}
      </Toolbar>

      <MultiActionDialog
        open={openDialog}
        onYes={handleYes}
        onCancel={handleCancel}
        clicked_option={clickedOption}
        count={selected?.length ?? 0}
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
