import Typography from "@mui/material/Typography";
import { Routes, Route } from "react-router-dom";
import Logo from "../../assets/logo-responsive.svg?react";
import { useDispatch, useSelector } from "react-redux";
//import { setToken } from "../../store/slices/appSlice.jsx";
import LoginIcon from "@mui/icons-material/Login";
import IconButton from "@mui/material/IconButton";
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

function ResetPassword() {
  const [showPassword, setShowPassword] = useState(false);
  const newPasswordId = useId();
  const confirmUsernameId = useId();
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

  useEffect(() => {
    if (login_result.isSuccess === true) {
      console.log(login_result.data);
      dispatch(setToken(login_result.data.token));
    }
  }, [login_result.isSuccess]);

  const handleLoginButton = () => {
    sendLogin({ username, password });
  };

  return (
    <>
      <Box
        sx={{
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          border: 1,
          borderColor: "divider",
          borderRadius: 4,
          p: 4,
        }}
      >
        <FormControl sx={{ m: 1, width: "25ch" }} variant="outlined">
          <InputLabel htmlFor={`${newPasswordId}-input`}>Username</InputLabel>
          <OutlinedInput
            id={`${newPasswordId}-input`}
            onChange={handleNewPasswordChange}
            // endAdornment={<InputAdornment position="end"></InputAdornment>}
            label="Password"
          />
        </FormControl>

        <FormControl sx={{ m: 1, width: "25ch" }} variant="outlined">
          <InputLabel htmlFor={`${confirmUsernameId}-input`}>
            Password
          </InputLabel>
          <OutlinedInput
            id={`${confirmUsernameId}-input`}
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
          startIcon=<LoginIcon />
          disabled={!(password && username)}
          onClick={handleLoginButton}
        >
          Change
        </Button>
      </Box>
    </>
  );
}

export default ResetPassword;
