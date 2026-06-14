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
import { useUpdateLoginMutation } from "../../store/slices/apiSlice";
import { setToken } from "../../store/slices/appSlice";
import MutationSnackbar from "../MutationSnackbar/MutationSnackbar";

function LocalLogin() {
  const [showSnackBar, setShowSnackBar] = useState(false);
  const [ErrorMessage, setErrorMessage] = useState("");

  const [showPassword, setShowPassword] = useState(false);
  const outlinedPasswordId = useId();
  const outlinedUsernameId = useId();
  const [password, setPassword] = useState(null);
  const [username, setUsername] = useState(null);
  const [sendLogin, login_result] = useUpdateLoginMutation();
  const dispatch = useDispatch();

  const handleClickShowPassword = () => setShowPassword((show) => !show);

  const handleMouseDownPassword = (event) => {
    event.preventDefault();
  };

  const handleMouseUpPassword = (event) => {
    event.preventDefault();
  };

  const handleUsernameChange = (event) => {
    setUsername(event.target.value);
  };

  const handlePasswordChange = (event) => {
    setPassword(event.target.value);
  };

  const handleCloseSnackbar = () => {
    setShowSnackBar(false);
    login_result.reset();
  };

  useEffect(() => {
    if (login_result.isSuccess === true) {
      dispatch(setToken(login_result.data.token));
    }
  }, [login_result.isSuccess]);

  useEffect(() => {
    if (login_result.isError === true) {
      const detail = login_result.error?.data?.detail;

      setErrorMessage(
        detail?.message
          ? detail.message
          : Array.isArray(detail)
          ? detail.map((e) => e.msg ?? e.message ?? String(e)).join(", ")
          : typeof detail === "string"
          ? detail
          : "Unknown error",
      );

      setShowSnackBar(true);
    }
  }, [login_result.isError]);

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
          <InputLabel htmlFor={`${outlinedUsernameId}-input`}>
            Username
          </InputLabel>
          <OutlinedInput
            id={`${outlinedUsernameId}-input`}
            onChange={handleUsernameChange}
            // endAdornment={<InputAdornment position="end"></InputAdornment>}
            label="Password"
          />
        </FormControl>

        <FormControl sx={{ m: 1, width: "25ch" }} variant="outlined">
          <InputLabel htmlFor={`${outlinedPasswordId}-input`}>
            Password
          </InputLabel>
          <OutlinedInput
            id={`${outlinedPasswordId}-input`}
            onChange={handlePasswordChange}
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
          Login
        </Button>
      </Box>
      <MutationSnackbar
        open={showSnackBar}
        mutation_result={login_result}
        success_message=""
        error_message={ErrorMessage}
        severity="error"
        onClose={handleCloseSnackbar}
      />
    </>
  );
}

export default LocalLogin;
