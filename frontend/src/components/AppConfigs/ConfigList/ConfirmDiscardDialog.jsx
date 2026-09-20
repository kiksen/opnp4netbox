import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";

const ConfirmDiscardDialog = ({ open, onCancel, onDiscard }) => {
  return (
    <Dialog maxWidth="xs" open={open}>
      <DialogTitle>Unsaved changes</DialogTitle>
      <DialogContent dividers>
        The current config has unsaved changes. Switching to another config will
        discard them.
      </DialogContent>
      <DialogActions>
        <Button autoFocus onClick={onCancel}>
          Cancel
        </Button>
        <Button color="error" onClick={onDiscard}>
          Discard
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default ConfirmDiscardDialog;
