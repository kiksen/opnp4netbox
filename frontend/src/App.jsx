import { useIsAuthenticated, useMsal } from "@azure/msal-react";
//import { setToken } from "./store/slices/appSlice.jsx";
import Box from "@mui/material/Box";
import Stack from "@mui/material/Stack";
import { useTheme } from "@mui/material/styles";
import Typography from "@mui/material/Typography";
import { useDispatch, useSelector } from "react-redux";
import { Outlet, Route, Routes } from "react-router-dom";

import GitHubIcon from "./assets/GitHub_Invertocat_Black.svg?react";
import AppConfigs from "./components/AppConfigs/AppConfigs.jsx";
import AppDevices from "./components/AppDevices/AppDevices.jsx";
import AppLogs from "./components/AppLogs/AppLogs.jsx";
import AppSettings from "./components/AppSettings/AppSettings.jsx";
import AppUsers from "./components/AppUsers/AppUsers.jsx";
import Login from "./components/Login/login.jsx";
import Navbar from "./components/Navbar/navbar.jsx";

function MainLayout() {
  //const [count, setCount] = useState(0)
  const theme = useTheme();
  const token = useSelector((state) => state.app.token);
  const logged_on_user = useSelector((state) => state.app.logged_on_user);

  const dispatch = useDispatch();

  //const { mode, systemMode } = useColorScheme();
  //console.log(mode); // "system"
  //console.log(systemMode); // "light" | "dark" based on the user's preference.

  const { instance, accounts } = useMsal();
  const isAuthenticated = useIsAuthenticated();

  if (!isAuthenticated && !token) return <Login />;

  console.log(logged_on_user);

  if (logged_on_user && logged_on_user.role.role == "NoPermission") {
    return (
      <>
        <Box
          sx={{
            display: "flex",
            flexDirection: "column",
            height: "100vh",
            overflow: "hidden",
          }}
        >
          {/* Navbar */}
          <Box>
            <Navbar />
          </Box>
          <Box>
            <Typography>You don&apos;t have any permissions.</Typography>
            <Typography>Your role: {logged_on_user.role.role}</Typography>
          </Box>
        </Box>
      </>
    );
  }

  return (
    <>
      {/* Gesamter Bildschirm */}
      <Box
        sx={{
          display: "flex",
          flexDirection: "column",
          height: "100vh",
          overflow: "hidden",
        }}
      >
        {/* Navbar */}
        <Box>
          <Navbar />
        </Box>
        {/* Hauptbereich mit drei Spalten
          flex: 1 -> die Box welche die Spalten enthält darf den ganzen Raum einnehmen der vorhanden ist. Was "1 1 auto" entspricht.
          minHeight: 0 erlaubt Flex die größe des Containers zu steuern. Er darf schrumpfen.
          Beim Handy stellt das Layout auf eine Spalte um. Alle Container sind nun untereinander, sonst nebeneinander.
        */}
        <Box
          sx={{
            minHeight: 0,
            display: "flex",
            flex: 1,
            flexDirection: { xs: "column", md: "row" },
            // justifyContent: "flex-start",
          }}
        >
          <Outlet />
        </Box>
        {/* Footer */}
        <Box
          component="footer"
          sx={{
            bgcolor: "primary.light",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            px: 4,
            py: 1,
          }}
        >
          <Stack direction="row" spacing={1.5} alignItems="baseline">
            <Typography>{"// Happy installing... //"}</Typography>
            <Typography variant="caption" color="text.secondary">
              build {import.meta.env.VITE_BUILD_TIME ?? "dev"}
            </Typography>
          </Stack>
          <a
            href="https://github.com/kiksen/opnp4netbox"
            target="_blank"
            rel="noopener noreferrer"
          >
            <GitHubIcon style={{ width: "1.5em", height: "1.5em" }} />
          </a>
        </Box>
        {/* Ende gesamter Bildschirm */}
      </Box>
    </>
  );
}

function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route path="/" element={<AppDevices />} />
        <Route path="/logs" element={<AppLogs />} />
        <Route path="/users" element={<AppUsers />} />
        <Route path="/configs" element={<AppConfigs />} />
        <Route path="/settings" element={<AppSettings />} />
        <Route path="*" element={<AppDevices />} />
      </Route>
    </Routes>
  );
}

export default App;
