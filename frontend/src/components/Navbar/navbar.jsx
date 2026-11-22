import { useIsAuthenticated } from "@azure/msal-react";
import ArticleIcon from "@mui/icons-material/Article";
import DescriptionIcon from "@mui/icons-material/Description";
import LogoutIcon from "@mui/icons-material/Logout";
import MonitorHeartIcon from "@mui/icons-material/MonitorHeart";
import PeopleIcon from "@mui/icons-material/People";
import RouterIcon from "@mui/icons-material/Router";
import SettingsIcon from "@mui/icons-material/Settings";
import BottomNavigation from "@mui/material/BottomNavigation";
import BottomNavigationAction from "@mui/material/BottomNavigationAction";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Typography from "@mui/material/Typography";
import { useEffect } from "react";
import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { Link } from "react-router-dom";

import Logo from "../../assets/logo-responsive.svg?react";
import { useGetMeQuery } from "../../store/slices/apiSlice";
import { setLoggedOnUser } from "../../store/slices/appSlice";
import useLogout from "../Auth/useLogout";

const Navbar = () => {
  const [value, setValue] = useState("/");
  const dispatch = useDispatch();
  const logged_on_user = useSelector((state) => state.app.logged_on_user);

  // read logged on user in navbar because it is always mounted!
  const token = useSelector((state) => state.app.token);
  const sessionExpired = useSelector((state) => state.app.session_expired);
  const isAuthenticated = useIsAuthenticated();
  const { data, isSuccess } = useGetMeQuery(undefined, {
    skip: sessionExpired || !(isAuthenticated || token),
  });

  useEffect(() => {
    if (isSuccess) {
      dispatch(setLoggedOnUser(data));
    }
  }, [isSuccess]);

  const handleLogout = useLogout();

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
          label="Configs"
          value="/configs"
          component={Link}
          to="/configs"
          icon={<ArticleIcon />}
        />
        {logged_on_user?.role?.role === "Admin" && (
          <BottomNavigationAction
            label="Status"
            value="/status"
            component={Link}
            to="/status"
            icon={<MonitorHeartIcon />}
          />
        )}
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
          label="Settings"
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
        {logged_on_user ? (
          <Typography level="h2">
            {logged_on_user?.preferred_username} (
            {logged_on_user?.role?.description})
          </Typography>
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
