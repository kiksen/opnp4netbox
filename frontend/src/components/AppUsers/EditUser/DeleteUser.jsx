import { useMsal } from "@azure/msal-react";
import DeleteForeverIcon from "@mui/icons-material/DeleteForever";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import Divider from "@mui/material/Divider";
import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import { useDeleteUserMutation } from "../../../store/slices/apiSlice";
import { setUserObj } from "../../../store/slices/appSlice";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar.jsx";

const DeleteUser = () => {
  const dispatch = useDispatch();
  const userObj = useSelector((state) => state.app.selected_user_obj);
  const logged_on_user = useSelector((state) => state.app.logged_on_user);
  const { accounts } = useMsal();
  const [deleteUser, result_deleteUser] = useDeleteUserMutation();
  const [snackBarDeleteUserOpen, setSnackBarDeleteUserOpen] = useState(false);
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);

  // the logged on entraId user must not delete itself
  const disable_delete_button =
    userObj?.user_type === "entraId" && userObj.oid === logged_on_user.oid;

  const handleDeleteUser = async () => {
    const pending = deleteUser({ id: userObj.id });
    setShowDeleteDialog(false);
    dispatch(setUserObj(null));

    // only errors are reported, the user list shows a successful delete
    const result = await pending;
    if (result.error) {
      setSnackBarDeleteUserOpen(true);
    }
  };

  const handleSnackbarCloseDeleteUser = () => {
    setSnackBarDeleteUserOpen(false);
    result_deleteUser.reset();
  };

  const errorMessageDeleteUser =
    result_deleteUser.error?.data?.detail?.message ?? "Unknown error!";

  return (
    <>
      <Divider sx={{ pb: 2 }}></Divider>
      <Box sx={{ pt: 2 }}>
        <Dialog maxWidth="xs" open={showDeleteDialog}>
          <DialogTitle>Delete User</DialogTitle>
          <DialogContent dividers>
            Delete {userObj.preferred_username}
          </DialogContent>
          <DialogActions>
            <Button autoFocus onClick={() => setShowDeleteDialog(false)}>
              Cancel
            </Button>
            <Button color="error" onClick={handleDeleteUser}>
              Yes
            </Button>
          </DialogActions>
        </Dialog>

        <Button
          sx={{ ml: 2 }}
          disabled={disable_delete_button}
          onClick={() => setShowDeleteDialog(true)}
          startIcon={<DeleteForeverIcon />}
        >
          Delete User
        </Button>

        <MutationSnackbar
          open={snackBarDeleteUserOpen}
          error_message={errorMessageDeleteUser}
          success_message={"Success"}
          mutation_result={result_deleteUser}
          onClose={handleSnackbarCloseDeleteUser}
          severity={"error"}
        />
      </Box>{" "}
    </>
  );
};

export default DeleteUser;
