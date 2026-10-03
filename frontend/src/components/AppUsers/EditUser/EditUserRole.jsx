import Alert from "@mui/material/Alert";
import FormControl from "@mui/material/FormControl";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import Select from "@mui/material/Select";
import Snackbar from "@mui/material/Snackbar";
import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import { useUpdateUserRoleMutation } from "../../../store/slices/apiSlice";
import InfoMessage from "../../Message/InfoMessage.jsx";

const EditUserRole = () => {
  /* Shows one device table entry */
  const dispatch = useDispatch();
  const roles = useSelector((state) => state.app.roles);
  const userObj = useSelector((state) => state.app.selected_user_obj);
  const logged_on_user = useSelector((state) => state.app.logged_on_user);

  // called if a user was changed by the permission dropdown menu
  const [updateUserRole, result_roleUpdate] = useUpdateUserRoleMutation();

  // the logged on user must not change its own role
  const dropdown_disable = userObj?.oid === logged_on_user.oid;

  /* role picked in the dropdown, remembered together with the user object it was
  picked for. As soon as another user is clicked or the user is refetched after the
  update (new userObj), the role of userObj is shown again.
  "NoPermission" is only a valid fallback so Select never renders without a value */
  const [picked, setPicked] = useState({ user: null, role: null });
  const roleValue =
    picked.user === userObj
      ? picked.role
      : (userObj?.role?.role ?? "NoPermission");
  const [snackBarPermissionOpen, setSnackBarPermissionOpen] = useState(false);

  // Roles are loaded in ListUser, so they don't need to be refetched if another user is clicked
  if (roles?.length === 0 || roles === undefined) {
    return <InfoMessage message="No roles found" severity="info" />;
  }

  const handleSnackbarClose = () => {
    setSnackBarPermissionOpen(false);
    // reset Error status
    result_roleUpdate.reset();
  };

  const handleChangeRole = async ({ target }) => {
    // update select
    setPicked({ user: userObj, role: target.value });
    // update API - will reload all users due to invalid tag users (all!)
    await updateUserRole({ id: userObj.id, role: target.value });
    // show snackbar once the role was changed (or failed)
    setSnackBarPermissionOpen(true);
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
          label="Permission"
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
