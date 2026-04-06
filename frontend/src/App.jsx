import Typography from "@mui/material/Typography";
import { Routes, Route, Outlet } from "react-router-dom";

import { useDispatch, useSelector } from "react-redux";
//import { setToken } from "./store/slices/appSlice.jsx";

import Box from "@mui/material/Box";
import { useColorScheme, useTheme } from "@mui/material/styles";

import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import { loginRequest } from "./msalConfig";
import { useEffect } from "react";
import Navbar from "./components/Navbar/navbar.jsx";
import Login from "./components/Login/login.jsx";
import AppUsers from "./components/AppUsers/AppUsers.jsx";
import AppLogs from "./components/AppLogs/AppLogs.jsx";
import AppDevices from "./components/AppDevices/AppDevices.jsx";
import AppSettings from "./components/AppSettings/AppSettings.jsx";
function MainLayout() {
  //const [count, setCount] = useState(0)
  const theme = useTheme();
  const count = useSelector((state) => state.app.selected_device_obj);

  const dispatch = useDispatch();

  //const { mode, systemMode } = useColorScheme();
  //console.log(mode); // "system"
  //console.log(systemMode); // "light" | "dark" based on the user's preference.

  const { instance, accounts } = useMsal();
  const isAuthenticated = useIsAuthenticated();

  // console.log(instance);
  // console.log(accounts);

  if (!isAuthenticated) return <Login />;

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
        <Box sx={{ bgcolor: "theme.palette.primary.main" }}>
          <footer>// © 2025 Meine Firma // {count?.id}</footer>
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
        <Route path="/settings" element={<AppSettings />} />
      </Route>
    </Routes>
  );
}

export default App;
