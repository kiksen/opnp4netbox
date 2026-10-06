import { useIsAuthenticated, useMsal } from "@azure/msal-react";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
//import { setToken } from "../../store/slices/appSlice.jsx";
import Divider from "@mui/material/Divider";
import { useColorScheme } from "@mui/material/styles";
import { useDispatch, useSelector } from "react-redux";

import Logo from "../../assets/logo-responsive.svg?react";
import { login_options } from "../../msalConfig";
import EntraLoginButton from "./Entra";
import LocalLogin from "./Local";

function Login() {
  //const [count, setCount] = useState(0)

  const count = useSelector((state) => state.app.value);
  const sessionExpired = useSelector((state) => state.app.session_expired);
  const dispatch = useDispatch();

  const { mode, systemMode } = useColorScheme();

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

      {sessionExpired && (
        <Alert severity="warning">
          Your session has expired. Please log in again.
        </Alert>
      )}

      {login_options.local_login && <LocalLogin />}

      {login_options.entra_login && login_options.local_login && (
        <Divider sx={{ width: "100%", maxWidth: 300 }}>or</Divider>
      )}
      {login_options.entra_login && <EntraLoginButton />}
    </Box>
  );
}

export default Login;
