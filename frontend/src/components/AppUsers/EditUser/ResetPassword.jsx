import Typography from "@mui/material/Typography";
import { Routes, Route } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";
//import { setToken } from "../../store/slices/appSlice.jsx";
import LoginIcon from "@mui/icons-material/Login";
import IconButton from "@mui/material/IconButton";
import LockIcon from "@mui/icons-material/Lock";
import Input from "@mui/material/Input";
import FilledInput from "@mui/material/FilledInput";
import OutlinedInput from "@mui/material/OutlinedInput";

import InputLabel from "@mui/material/InputLabel";
import InputAdornment from "@mui/material/InputAdornment";
import FormHelperText from "@mui/material/FormHelperText";
import FormControl from "@mui/material/FormControl";
import TextField from "@mui/material/TextField";
import Visibility from "@mui/icons-material/Visibility";
import VisibilityOff from "@mui/icons-material/VisibilityOff";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useId, useState, useEffect } from "react";
import {
  useResetPasswordMutation,
  useUpdateLoginMutation,
} from "../../../store/slices/apiSlice";
import { setToken } from "../../../store/slices/appSlice";
import { Divider } from "@mui/material";

function ResetPassword() {
  const dispatch = useDispatch();

  // selected user
  const userObj = useSelector((state) => state.app.selected_user_obj);

  // show SnackBar
  const [showSnackbar, setShowSnackbar] = useState(false);

  // reveal password
  const [showPassword, setShowPassword] = useState(false);

  // Ids for form
  const newPasswordId = useId();
  const confirmPasswordId = useId();

  // variables for new and confirm password
  const [new_password, setNewPassword] = useState("");
  const [confirm_password, setConfirmPassword] = useState("");

  const [reset_password, result_reset_password] = useResetPasswordMutation();

  const handleClickShowPassword = () => setShowPassword((show) => !show);

  useEffect(() => {
    if (result_reset_password.isSuccess || result_reset_password.isError) {
      setShowSnackbar(true);
    }
  }, [result_reset_password.isSuccess, result_reset_password.isError]);

  const handleMouseDownPassword = (event) => {
    event.preventDefault();
  };

  const handleMouseUpPassword = (event) => {
    event.preventDefault();
  };

  const handleNewPasswordChange = (event) => {
    setNewPassword(event.target.value);
  };

  const handleConfirmPasswordChange = (event) => {
    setConfirmPassword(event.target.value);
  };

  const handleChangePasswordButton = (event) => {
    //event.preventDefault();
    reset_password({ id: userObj.id, password_clear: new_password });
    setNewPassword("");
    setConfirmPassword("");
  };

  const handleSnackbarClose = (event) => {
    setShowSnackbar(false);
    // reset lifecycle
    result_reset_password.reset();
  };

  // only show password change component if a local use is selected
  if (userObj.user_type != "local") return null;

  console.log(result_reset_password);

  return (
    <>
      <Divider sx={{ pt: 2 }}></Divider>
      <Box sx={{ pt: 2 }}>
        <FormControl sx={{ m: 1, width: "25ch" }} variant="outlined">
          <InputLabel htmlFor={`${newPasswordId}-input`}>Password</InputLabel>
          <OutlinedInput
            id={`${newPasswordId}-input`}
            onChange={handleNewPasswordChange}
            value={new_password}
            type={showPassword ? "text" : "password"}
            // endAdornment={<InputAdornment position="end"></InputAdornment>}
            label="Password"
          />
        </FormControl>

        <FormControl sx={{ m: 1, width: "25ch" }} variant="outlined">
          <InputLabel htmlFor={`${confirmPasswordId}-input`}>
            Confirm
          </InputLabel>
          <OutlinedInput
            id={`${confirmPasswordId}-input`}
            onChange={handleConfirmPasswordChange}
            type={showPassword ? "text" : "password"}
            value={confirm_password}
            endAdornment={
              <InputAdornment position="end">
                <IconButton
                  aria-label={
                    showPassword ? "hide the password" : "display the password"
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
            label="Password"
          />
        </FormControl>
        <Button
          sx={{ m: 1, width: "27ch" }}
          variant="outlined"
          size="large"
          startIcon=<LockIcon />
          disabled={!(new_password === confirm_password && new_password != "")}
          onClick={handleChangePasswordButton}
        >
          Change
        </Button>
      </Box>

      <MutationSnackbar
        open={showSnackbar}
        mutation_result={result_reset_password}
        success_message={result_reset_password?.data?.detail?.message}
        error_message={result_reset_password?.data?.detail?.message}
        severity={result_reset_password.isError ? "error" : "success"}
        onClose={handleSnackbarClose}
      />
    </>
  );
}

export default ResetPassword;
