import Typography from "@mui/material/Typography";
import { Routes, Route } from "react-router-dom";

import { useDispatch, useSelector } from "react-redux";
//import { setToken } from "../../store/slices/appSlice.jsx";
import MicrosoftEntraIDIcon from "../../assets/MicrosoftEntraID.svg";

import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import { loginRequest } from "../../msalConfig";
import { useEffect } from "react";

function Login() {
  //const [count, setCount] = useState(0)

  const count = useSelector((state) => state.app.value);
  const dispatch = useDispatch();

  const { mode, systemMode } = useColorScheme();
  //console.log(mode); // "system"
  //console.log(systemMode); // "light" | "dark" based on the user's preference.

  const { instance, accounts } = useMsal();
  const isAuthenticated = useIsAuthenticated();

  const login = () => {
    //.loginPopup(loginRequest)
    // .loginRedirect(loginRequest)

    instance
      .loginRedirect(loginRequest)
      .then((response) => {
        //console.log("Login success:", response);

        //console.log(instance.getAccount());

        instance.acquireTokenSilent(loginRequest).then((tokenResponse) => {
          //console.log("Hier token! ", tokenResponse);
          //dispatch(setToken(tokenResponse.idToken));
        });
      })
      .catch((err) => console.log("Login failed:", err));
  };

  // useEffect(() => {
  //   console.log("Token ", accounts[0]?.username);
  //   //dispatch(setToken(accounts[0]?.idToken));
  // }, [isAuthenticated, accounts]);

  return (
    <Box
      sx={{
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        height: "100vh",
        bgcolor: "secondary",
      }}
    >
      <Button
        size="large"
        startIcon={
          <img
            src={MicrosoftEntraIDIcon}
            alt="Microsoft Entra ID"
            style={{ width: 24, height: 24 }}
          />
        }
        onClick={login}
      >
        Login with Azure AD
      </Button>
    </Box>
  );
}

export default Login;
