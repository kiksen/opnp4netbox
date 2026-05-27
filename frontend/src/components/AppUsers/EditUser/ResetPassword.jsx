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

import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useId, useState, useEffect } from "react";
import { useUpdateLoginMutation } from "../../../store/slices/apiSlice";
import { setToken } from "../../../store/slices/appSlice";
import { Divider } from "@mui/material";

function ResetPassword() {
  const [showPassword, setShowPassword] = useState(false);
  const newPasswordId = useId();
  const confirmPasswordId = useId();
  const [new_password, setNewPassword] = useState(null);
  const [confirm_password, setConfirmPassword] = useState(null);
  const dispatch = useDispatch();

  const handleClickShowPassword = () => setShowPassword((show) => !show);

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

  const handleChangePasswordButton = () => {
    sendLogin({ username, password });
  };

  return (
    <>
      <Divider sx={{ pt: 2 }}></Divider>
      <Box sx={{ pt: 2 }}>
        <FormControl sx={{ m: 1, width: "25ch" }} variant="outlined">
          <InputLabel htmlFor={`${newPasswordId}-input`}>Password</InputLabel>
          <OutlinedInput
            id={`${newPasswordId}-input`}
            onChange={handleNewPasswordChange}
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
          disabled={
            !(new_password === confirm_password && new_password != null)
          }
          onClick={handleChangePasswordButton}
        >
          Change
        </Button>
      </Box>
    </>
  );
}

export default ResetPassword;
