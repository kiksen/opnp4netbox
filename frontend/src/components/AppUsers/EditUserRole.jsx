import { useEffect, useState, useRef } from "react";
import { Typography } from "@mui/material";
import DeleteForeverIcon from "@mui/icons-material/DeleteForever";
import { useSelector, useDispatch } from "react-redux";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import FormControl from "@mui/material/FormControl";
import Select from "@mui/material/Select";
import Box from "@mui/material/Box";
import DialogTitle from "@mui/material/DialogTitle";
import DialogContent from "@mui/material/DialogContent";
import DialogActions from "@mui/material/DialogActions";
import Dialog from "@mui/material/Dialog";
import { useMsal } from "@azure/msal-react";

import Snackbar from "@mui/material/Snackbar";

import ErrorMessage from "../Message/ErrorMessage";
import {
  useGetUserQuery,
  useUpdateUserRoleMutation,
  useGetSitesQuery,
  useDeleteUserSiteMutation,
  useUpdateUserSiteMutation,
  useDeleteUserMutation,
} from "../../store/slices/apiSlice";
import { setUserObj } from "../../store/slices/appSlice";

import Alert from "@mui/material/Alert";
import InfoMessage from "../Message/InfoMessage.jsx";

import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
import ListItemIcon from "@mui/material/ListItemIcon";
import ListItemText from "@mui/material/ListItemText";
import Checkbox from "@mui/material/Checkbox";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import MutationSnackbar from "../MutationSnackbar/MutationSnackbar.jsx";

const EditUserRole = () => {
  /* Shows one device table entry */
  const dispatch = useDispatch();
  const roles = useSelector((state) => state.app.roles);
  const userObj = useSelector((state) => state.app.selected_user_obj);

  const { accounts } = useMsal();
  const [disable_delete_button, set_disable_delete_button] = useState(false);

  // called if a user was changed by the permission dropdown menu
  const [updateUserRole, result_roleUpdate] = useUpdateUserRoleMutation();

  // used by the checkboxes on sites
  const [updateUserSite, result_userUpdate] = useUpdateUserSiteMutation();
  const [deleteUserSite, result_deleteUserSite] = useDeleteUserSiteMutation();

  /* muss einen gültigen Wert haben, welcher ist egal damit es kein Problem beim rendern von Select gibt,
  ursprünglich war hier userObj.role.role, aber das ist zu dem Zeitpunkt nicht sicher geladen */
  const [roleValue, setRoleValue] = useState("NoPermission");
  const [snackBarPermissionOpen, setSnackBarPermissionOpen] = useState(false);

  // delete a user
  const [deleteUser, result_deleteUser] = useDeleteUserMutation();
  // Snackbar if the deletion of a user failed. Success is not shown
  const [snackBarDeleteUserOpen, setSnackBarDeleteUserOpen] = useState(false);
  // Dialog which asked if the user want to delete a user
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);

  const {
    isSuccess: isSuccessUser,
    isError: isErrorUser,
    error: errorUser,
    isLoading: isLoadingUser,
    data: user,
    refetch: refetchUser,
  } = useGetUserQuery(userObj?.id, { skip: !userObj });

  const {
    isSuccess: isSuccessSites,
    isError: isErrorSites,
    error: errorSites,
    isLoading: isLoadingSites,
    data: sites,
    refetch: refetchSites,
  } = useGetSitesQuery();

  useEffect(() => {
    // User was clicked, set current role of user
    if (userObj) {
      // update drop down bux when user changes
      setRoleValue(userObj.role.role);

      if (userObj.user_type === "entraId") {
        // Disable delete user butotn if you try to delete  yourself. I only "know" who I am from the  entra token.
        // this feature is currently not for local users,  but the  backend  will protect the user  from deleting himself.

        if (userObj.oid === accounts[0].localAccountId) {
          set_disable_delete_button(true);
        } else {
          set_disable_delete_button(false);
        }
      }
    }
  }, [userObj]);

  useEffect(() => {
    // wenn sich der user durch ein updateUserSites geändert hat, dann wird dieser refetched bzw. invalidated. Deshalb muss ich auch userObj ändern
    if (user) {
      dispatch(setUserObj(user));
    }
  }, [user]);

  useEffect(() => {
    // Show snackbar if user role was changed
    if (result_roleUpdate.status !== "uninitialized") {
      setSnackBarPermissionOpen(true);
    }
    //console.log("SetSnackbar ", result);
  }, [result_roleUpdate.isError, result_roleUpdate.isSuccess]);

  useEffect(() => {
    // Show snackbar if user was deleted. Is only shown if deleting the user created an error.
    console.log("delete user changed ", result_deleteUser.status);
    if (result_deleteUser.status !== "uninitialized") {
      setSnackBarDeleteUserOpen(true);
    }
  }, [result_deleteUser.isError]);

  // Users
  if (!userObj) {
    return <InfoMessage message="No user selected" severity="info" />;
  }

  if (isLoadingUser) {
    return <InfoMessage message="Users loading..." severity="info" />;
  }
  if (isErrorUser) return <ErrorMessage error={errorUser} />;

  // Sites
  if (isLoadingSites)
    return <InfoMessage message="Loading sites..." severity="info" />;

  if (isErrorSites) return <ErrorMessage error={errorSites} />;

  // Roles
  if (roles?.length === 0 || roles === undefined) {
    return <InfoMessage message="No roles found" severity="info" />;
  }

  const handleSnackbarClose = () => {
    setSnackBarPermissionOpen(false);
    // reset Error status
    result_roleUpdate.reset();
  };

  const handleChangeRole = ({ target }) => {
    // update select
    setRoleValue(target.value);
    // update API - will reload all users due to invalid tag users (all!)
    updateUserRole({ id: userObj.id, role: target.value });
  };

  const handleSiteCheckBoxChange = (site_slug, isChecked) => {
    if (isChecked) {
      updateUserSite({ id: userObj.id, site_slug });
    } else {
      deleteUserSite({ id: userObj.id, site_slug });
    }
    // refetchSites(); -> ist nicht nötig, wegen invalidate tag!
  };

  const handleDeleteUser = () => {
    deleteUser({ id: userObj.id });
    //deleteUser({ id: 800 });
    setShowDeleteDialog(false);
    dispatch(setUserObj(null));
  };

  const handleSnackbarCloseDeleteUser = () => {
    setSnackBarDeleteUserOpen(false);
    result_deleteUser.reset();
  };

  // ChatGPT Vorschlag: const selectedSites = userObj?.sites?.map(s => s.slug) ?? [];
  const selectedSites = userObj.sites.map((item) => item.slug);

  const errorMessage =
    result_roleUpdate.error?.data?.detail?.message ?? "Unknown error!";

  const errorMessageDeleteUser =
    result_deleteUser.error?.data?.detail?.message ?? "Unknown error!";

  return (
    <>
      <FormControl fullWidth sx={{ pb: 2 }}>
        <InputLabel id="demo-simple-select-label">Permission</InputLabel>
        <Select
          labelId="demo-simple-select-label"
          id="demo-simple-select"
          value={roleValue}
          label="Role"
          onChange={handleChangeRole}
        >
          {roles.map((value) => (
            <MenuItem key={value} value={value}>
              {value}
            </MenuItem>
          ))}
        </Select>
      </FormControl>

      <List>
        {sites.map((site) => (
          <ListItem key={site.id}>
            <ListItemButton sx={{}}>
              <Checkbox
                edge="start"
                checked={selectedSites.includes(site.slug)}
                disableRipple
                onChange={(event) =>
                  handleSiteCheckBoxChange(site.slug, event.target.checked)
                }
              />
              <ListItemText>{site.display}</ListItemText>
            </ListItemButton>
          </ListItem>
        ))}
      </List>

      <Dialog maxWidth="xs" open={showDeleteDialog}>
        <DialogTitle>Delete User</DialogTitle>
        <DialogContent dividers>Delete {user.preferred_username}</DialogContent>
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

      {/* Change Permission snackbar */}
      <Snackbar
        open={snackBarPermissionOpen}
        anchorOrigin={{ horizontal: "center", vertical: "bottom" }}
        autoHideDuration={3000}
        onClose={handleSnackbarClose}
        //message="Note archived"
        //action={action}
      >
        <Alert
          onClose={handleSnackbarClose}
          severity={result_roleUpdate.isError ? "error" : "success"}
          variant="filled"
          sx={{ width: "100%" }}
        >
          {result_roleUpdate?.isError
            ? errorMessage
            : result_roleUpdate.isSuccess
            ? `Success - role set to ${roleValue}`
            : "unknown error"}
          {/* {isError ? "Fehler beim Speichern" : "Erfolgreich gespeichert"} */}
        </Alert>
      </Snackbar>
    </>
  );
};

export default EditUserRole;
