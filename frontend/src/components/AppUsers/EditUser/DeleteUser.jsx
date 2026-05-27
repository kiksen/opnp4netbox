import { useEffect, useState } from "react";
import DeleteForeverIcon from "@mui/icons-material/DeleteForever";
import { useSelector, useDispatch } from "react-redux";
import DialogTitle from "@mui/material/DialogTitle";
import DialogContent from "@mui/material/DialogContent";
import DialogActions from "@mui/material/DialogActions";
import Dialog from "@mui/material/Dialog";
import { useMsal } from "@azure/msal-react";
import Button from "@mui/material/Button";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar.jsx";
import { useDeleteUserMutation } from "../../../store/slices/apiSlice";
import { setUserObj } from "../../../store/slices/appSlice";
import InfoMessage from "../../Message/InfoMessage.jsx";
import Divider from "@mui/material/Divider";
import Box from "@mui/material/Box";

const DeleteUser = () => {
  const dispatch = useDispatch();
  const userObj = useSelector((state) => state.app.selected_user_obj);
  const { accounts } = useMsal();
  const [disable_delete_button, set_disable_delete_button] = useState(false);
  const [deleteUser, result_deleteUser] = useDeleteUserMutation();
  const [snackBarDeleteUserOpen, setSnackBarDeleteUserOpen] = useState(false);
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);

  useEffect(() => {
    if (userObj?.user_type === "entraId") {
      set_disable_delete_button(userObj.oid === accounts[0].localAccountId);
    } else {
      set_disable_delete_button(false);
    }
  }, [userObj]);

  useEffect(() => {
    if (result_deleteUser.status !== "uninitialized") {
      setSnackBarDeleteUserOpen(true);
    }
  }, [result_deleteUser.isError]);

  if (!userObj) {
    return <InfoMessage message="No user selected" severity="info" />;
  }

  const handleDeleteUser = () => {
    deleteUser({ id: userObj.id });
    setShowDeleteDialog(false);
    dispatch(setUserObj(null));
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
