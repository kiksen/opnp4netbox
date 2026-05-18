import Typography from "@mui/material/Typography";
import { Routes, Route } from "react-router-dom";
import Logo from "../../assets/logo-responsive.svg?react";
import { useDispatch, useSelector } from "react-redux";
//import { setToken } from "../../store/slices/appSlice.jsx";
import MicrosoftEntraIDIcon from "../../assets/MicrosoftEntraID.svg";

import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useMsal } from "@azure/msal-react";
import { loginRequest } from "../../msalConfig";
import { useEffect } from "react";

function EntraLoginButton() {
  const { instance, accounts } = useMsal();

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

  return (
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
      <Button
        sx={{ m: 1, width: "27ch", maxWidth: "100%" }}
        variant="outlined"
        size="large"
        startIcon={
          <img
            src={MicrosoftEntraIDIcon}
            alt="Microsoft Entra ID"
            style={{ width: 25, height: 25 }}
          />
        }
        onClick={login}
      >
        Login with Entra ID
      </Button>
    </Box>
  );
}

export default EntraLoginButton;
