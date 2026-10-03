import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import TextField from "@mui/material/TextField";
import { useId, useState } from "react";
import { useDispatch } from "react-redux";

import { useCreateConfigMutation } from "../../../store/slices/apiSlice";
import { setConfigDirty, setConfigObj } from "../../../store/slices/appSlice";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar";

const NewConfigDialog = ({ open, onClose }) => {
  const dispatch = useDispatch();

  const nameId = useId();
  const descriptionId = useId();

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [showSnackbar, setShowSnackbar] = useState(false);

  const [createConfig, result_createConfig] = useCreateConfigMutation();

  const resetForm = () => {
    setName("");
    setDescription("");
  };

  // empty the form on every way out, so the dialog always opens with an empty form
  const handleClose = () => {
    resetForm();
    onClose();
  };

  const handleCreate = async () => {
    try {
      const created = await createConfig({
        name: name.trim(),
        description: description.trim() || null,
        content: "",
      }).unwrap();

      // open the new (empty) config right away
      dispatch(setConfigDirty(false));
      dispatch(setConfigObj(created));
      handleClose();
    } catch {
      // the snackbar shows the error, keep the dialog open so the name can be fixed
    }
    setShowSnackbar(true);
  };

  const handleSnackbarClose = () => {
    setShowSnackbar(false);
    result_createConfig.reset();
  };

  return (
    <>
      <Dialog fullWidth maxWidth="sm" open={open}>
        <DialogTitle>New config</DialogTitle>
        <DialogContent dividers>
          <Box sx={{ display: "flex", flexDirection: "column", gap: 2, pt: 1 }}>
            <TextField
              id={`${nameId}-input`}
              label="Name"
              value={name}
              autoFocus
              slotProps={{ htmlInput: { maxLength: 75 } }}
              onChange={(event) => setName(event.target.value)}
            />
            <TextField
              id={`${descriptionId}-input`}
              label="Description"
              value={description}
              slotProps={{ htmlInput: { maxLength: 255 } }}
              onChange={(event) => setDescription(event.target.value)}
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={handleClose}>Cancel</Button>
          <Button
            loading={result_createConfig.isLoading}
            disabled={!name.trim()}
            onClick={handleCreate}
          >
            Create
          </Button>
        </DialogActions>
      </Dialog>

      <MutationSnackbar
        open={showSnackbar}
        mutation_result={result_createConfig}
        success_message={`Config '${result_createConfig.data?.name}' created!`}
        error_message={
          result_createConfig?.error?.data?.detail?.message ?? "Unknown error!"
        }
        severity={result_createConfig.isError ? "error" : "success"}
        onClose={handleSnackbarClose}
      />
    </>
  );
};

export default NewConfigDialog;
