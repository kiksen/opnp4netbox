import Typography from "@mui/material/Typography";
import { Routes, Route } from "react-router-dom";
import Logo from "../../assets/logo-responsive.svg?react";
import { useDispatch, useSelector } from "react-redux";
//import { setToken } from "../../store/slices/appSlice.jsx";
import MicrosoftEntraIDIcon from "../../assets/MicrosoftEntraID.svg";
import Divider from "@mui/material/Divider";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import { loginRequest } from "../../msalConfig";
import { useEffect } from "react";
import LocalLogin from "./Local";
import EntraLoginButton from "./Entra";
import { login_options } from "../../msalConfig";

function Login() {
  //const [count, setCount] = useState(0)

  const count = useSelector((state) => state.app.value);
  const dispatch = useDispatch();

  const { mode, systemMode } = useColorScheme();
  //console.log(mode); // "system"
  //console.log(systemMode); // "light" | "dark" based on the user's preference.

  const { instance, accounts } = useMsal();
  const isAuthenticated = useIsAuthenticated();

  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        height: "100vh",
        overflow: "hidden",
        py: 2,
        gap: 2,
        bgcolor: "secondary",
      }}
    >
      <Box
        sx={{
          flex: 1,
          minHeight: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          width: "clamp(150px, 30vw, 320px)",
        }}
      >
        <Logo style={{ maxHeight: "100%", maxWidth: "100%", width: "auto" }} />
      </Box>

      {login_options.local_login && <LocalLogin />}

      {login_options.entra_login && login_options.local_login && (
        <Divider sx={{ width: "100%", maxWidth: 300 }}>or</Divider>
      )}
      {login_options.entra_login && <EntraLoginButton />}
    </Box>
  );
}

export default Login;
