import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";

const DeleteConfigDialog = ({ open, name, onCancel, onConfirm }) => {
  return (
    <Dialog maxWidth="xs" open={open}>
      <DialogTitle>Delete config</DialogTitle>
      <DialogContent dividers>Delete &apos;{name}&apos;?</DialogContent>
      <DialogActions>
        <Button autoFocus onClick={onCancel}>
          Cancel
        </Button>
        <Button color="error" onClick={onConfirm}>
          Yes
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default DeleteConfigDialog;
