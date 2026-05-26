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

import ErrorMessage from "../../Message/ErrorMessage";
import {
  useGetUserQuery,
  useUpdateUserRoleMutation,
  useGetSitesQuery,
  useDeleteUserSiteMutation,
  useUpdateUserSiteMutation,
  useDeleteUserMutation,
} from "../../../store/slices/apiSlice";
import { setUserObj } from "../../../store/slices/appSlice";

import Alert from "@mui/material/Alert";
import InfoMessage from "../../Message/InfoMessage.jsx";

import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
import ListItemIcon from "@mui/material/ListItemIcon";
import ListItemText from "@mui/material/ListItemText";
import Checkbox from "@mui/material/Checkbox";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar.jsx";

const EditUserRole = () => {
  /* Shows one device table entry */
  const dispatch = useDispatch();
  const roles = useSelector((state) => state.app.roles);
  const userObj = useSelector((state) => state.app.selected_user_obj);

  const { accounts } = useMsal();

  // called if a user was changed by the permission dropdown menu
  const [updateUserRole, result_roleUpdate] = useUpdateUserRoleMutation();

  // enalbe / disable dropdown box
  const [dropdown_disable, set_dropdown_disable] = useState(false);

  /* muss einen gültigen Wert haben, welcher ist egal damit es kein Problem beim rendern von Select gibt,
  ursprünglich war hier userObj.role.role, aber das ist zu dem Zeitpunkt nicht sicher geladen */
  const [roleValue, setRoleValue] = useState("NoPermission");
  const [snackBarPermissionOpen, setSnackBarPermissionOpen] = useState(false);

  const {
    isSuccess: isSuccessUser,
    isError: isErrorUser,
    error: errorUser,
    isLoading: isLoadingUser,
    data: user,
    refetch: refetchUser,
  } = useGetUserQuery(userObj?.id, { skip: !userObj });

  useEffect(() => {
    // User was clicked, set current role of user
    if (userObj) {
      // update drop down bux when user changes
      setRoleValue(userObj.role.role);

      if (userObj.oid === accounts[0].localAccountId) {
        set_dropdown_disable(true);
      } else {
        set_dropdown_disable(false);
      }
    }
  }, [userObj]);

  useEffect(() => {
    // Show snackbar if user role was changed
    if (result_roleUpdate.status !== "uninitialized") {
      setSnackBarPermissionOpen(true);
    }
    //console.log("SetSnackbar ", result);
  }, [result_roleUpdate.isError, result_roleUpdate.isSuccess]);

  console.log(userObj);

  // Users
  if (!userObj) {
    return <InfoMessage message="No user selected" severity="info" />;
  }

  if (isLoadingUser) {
    return <InfoMessage message="Users loading..." severity="info" />;
  }
  if (isErrorUser) return <ErrorMessage error={errorUser} />;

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

  const errorMessage =
    result_roleUpdate.error?.data?.detail?.message ?? "Unknown error!";

  return (
    <>
      <FormControl fullWidth sx={{ pb: 2 }} disabled={dropdown_disable}>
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
