import PersonAddIcon from "@mui/icons-material/PersonAdd";
import Visibility from "@mui/icons-material/Visibility";
import VisibilityOff from "@mui/icons-material/VisibilityOff";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import FormControl from "@mui/material/FormControl";
import IconButton from "@mui/material/IconButton";
import InputAdornment from "@mui/material/InputAdornment";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import OutlinedInput from "@mui/material/OutlinedInput";
import Select from "@mui/material/Select";
import { useEffect, useId, useState } from "react";
import { useSelector } from "react-redux";

import { useCreateUserMutation } from "../../../store/slices/apiSlice";
import InfoMessage from "../../Message/InfoMessage.jsx";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar";

const NewUser = () => {
  const roles = useSelector((state) => state.app.roles);

  const emailId = useId();
  const newPasswordId = useId();
  const confirmPasswordId = useId();

  const [email, setEmail] = useState("");
  const [new_password, setNewPassword] = useState("");
  const [confirm_password, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [role, setRole] = useState("NoPermission");

  const [showSnackbar, setShowSnackbar] = useState(false);

  const [create_user, result_create_user] = useCreateUserMutation();

  const handleClickShowPassword = () => setShowPassword((show) => !show);

  const handleMouseDownPassword = (event) => {
    event.preventDefault();
  };

  const handleMouseUpPassword = (event) => {
    event.preventDefault();
  };

  const resetForm = () => {
    setEmail("");
    setNewPassword("");
    setConfirmPassword("");
    setRole("NoPermission");
  };

  useEffect(() => {
    if (result_create_user.isSuccess || result_create_user.isError) {
      setShowSnackbar(true);
    }

    if (result_create_user.isSuccess) {
      resetForm();
    }
  }, [result_create_user.isSuccess, result_create_user.isError]);

  if (roles?.length === 0 || roles === undefined) {
    return <InfoMessage message="No roles found" severity="info" />;
  }

  const handleCreateButton = () => {
    create_user({
      preferred_username: email,
      password_clear: new_password,
      name: email,
      role,
      sites: [],
    });
  };

  const handleCancelButton = () => {
    resetForm();
  };

  const handleSnackbarClose = () => {
    setShowSnackbar(false);
    result_create_user.reset();
  };

  return (
    <>
      <Box sx={{ pt: 2 }}>
        <Box>
          <FormControl sx={{ m: 1, width: "25ch" }} variant="outlined">
            <InputLabel id="new-user-role-label">Permission</InputLabel>
            <Select
              labelId="new-user-role-label"
              id="new-user-role"
              value={role}
              label="Permission"
              onChange={(event) => setRole(event.target.value)}
            >
              {roles.map((value) => (
                <MenuItem key={value} value={value}>
                  {value}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Box>

        <Box>
          <FormControl sx={{ m: 1, width: "25ch" }} variant="outlined">
            <InputLabel htmlFor={`${emailId}-input`}>Email</InputLabel>
            <OutlinedInput
              id={`${emailId}-input`}
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              label="Email"
            />
          </FormControl>
        </Box>

        <Box>
          <FormControl sx={{ m: 1, width: "25ch" }} variant="outlined">
            <InputLabel htmlFor={`${newPasswordId}-input`}>
              Password
            </InputLabel>
            <OutlinedInput
              id={`${newPasswordId}-input`}
              onChange={(event) => setNewPassword(event.target.value)}
              value={new_password}
              type={showPassword ? "text" : "password"}
              label="Password"
            />
          </FormControl>

          <FormControl sx={{ m: 1, width: "25ch" }} variant="outlined">
            <InputLabel htmlFor={`${confirmPasswordId}-input`}>
              Confirm
            </InputLabel>
            <OutlinedInput
              id={`${confirmPasswordId}-input`}
              onChange={(event) => setConfirmPassword(event.target.value)}
              type={showPassword ? "text" : "password"}
              value={confirm_password}
              endAdornment={
                <InputAdornment position="end">
                  <IconButton
                    aria-label={
                      showPassword
                        ? "hide the password"
                        : "display the password"
                    }
                    onClick={handleClickShowPassword}
                    onMouseDown={handleMouseDownPassword}
                    onMouseUp={handleMouseUpPassword}
                    edge="end"
                  >
                    {showPassword ? <VisibilityOff /> : <Visibility />}
                  </IconButton>
                </InputAdornment>
              }
              label="Confirm"
            />
          </FormControl>
        </Box>

        <Box sx={{ width: "100%" }}>
          <Button
            sx={{ m: 1, width: "27ch" }}
            variant="outlined"
            size="large"
            startIcon={<PersonAddIcon />}
            disabled={
              !(
                email &&
                new_password === confirm_password &&
                new_password != ""
              )
            }
            onClick={handleCreateButton}
          >
            Create
          </Button>

          <Button
            sx={{ m: 1, width: "27ch" }}
            variant="outlined"
            size="large"
            onClick={handleCancelButton}
          >
            Cancel
          </Button>
        </Box>
      </Box>

      <MutationSnackbar
        open={showSnackbar}
        mutation_result={result_create_user}
        success_message={result_create_user?.data?.detail?.message}
        error_message={result_create_user?.error?.data?.detail?.message}
        severity={result_create_user.isError ? "error" : "success"}
        onClose={handleSnackbarClose}
      />
    </>
  );
};

export default NewUser;
