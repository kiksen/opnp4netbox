import Typography from "@mui/material/Typography";
import { Link } from "react-router-dom";

import { useDispatch, useSelector } from "react-redux";
//import { setToken } from "../../store/slices/appSlice.jsx";
import Logo from "../../assets/logo-responsive.svg?react";

import PeopleIcon from "@mui/icons-material/People";
import DescriptionIcon from "@mui/icons-material/Description";
import RouterIcon from "@mui/icons-material/Router";
import SettingsIcon from "@mui/icons-material/Settings";

import BottomNavigation from "@mui/material/BottomNavigation";
import BottomNavigationAction from "@mui/material/BottomNavigationAction";

import LogoutIcon from "@mui/icons-material/Logout";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import { useEffect } from "react";
import { useState } from "react";

const Navbar = () => {
  const [value, setValue] = useState("/");

  const { instance, accounts } = useMsal();

  const handleLogout = () => {
    //console.log("Logout baby! ", instance);
    instance.logoutPopup();
  };

  return (
    <Box
      sx={{
        p: 1,
        display: "flex",
        bgcolor: "primary.light",
        justifyContent: "space-between",
        alignItems: "center",
      }}
    >
      <Box sx={{ display: "flex", alignItems: "center", gap: 1, flex: 1 }}>
        <Box sx={{ width: "4vw" }}>
          <Logo style={{ width: "100%", height: "auto" }} />
        </Box>
        <Typography level="h2">opnp-4-netbox</Typography>
      </Box>
      <BottomNavigation
        showLabels
        value={value}
        onChange={(event, newValue) => {
          setValue(newValue);
        }}
        sx={{ bgcolor: "primary.light" }}
      >
        <BottomNavigationAction
          label="Devices"
          value="/"
          component={Link}
          to="/"
          icon={<RouterIcon />}
        />
        <BottomNavigationAction
          label="Logs"
          value="/logs"
          component={Link}
          to="/logs"
          icon={<DescriptionIcon />}
        />
        <BottomNavigationAction
          label="Users"
          value="/users"
          component={Link}
          to="/users"
          icon={<PeopleIcon />}
        />
        <BottomNavigationAction
          label="settings"
          value="/settings"
          component={Link}
          to="/settings"
          icon={<SettingsIcon />}
        />
      </BottomNavigation>
      <Box
        sx={{
          display: "flex",
          alignItems: "center",
          gap: 2,
          flex: 1,
          justifyContent: "flex-end",
        }}
      >
        {accounts.length > 0 ? (
          <Typography level="h2">{accounts[0].username}</Typography>
        ) : (
          "no accounts found"
        )}

        <Button
          startIcon={<LogoutIcon fontSize="large" />}
          onClick={handleLogout}
        >
          Logout
        </Button>
      </Box>
    </Box>
  );
};

export default Navbar;
