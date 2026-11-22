import { useIsAuthenticated } from "@azure/msal-react";
//import { setToken } from "./store/slices/appSlice.jsx";
import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useSelector } from "react-redux";
import { Navigate, Outlet, Route, Routes } from "react-router-dom";

import GitHubIcon from "./assets/GitHub_Invertocat_Black.svg?react";
import AppConfigs from "./components/AppConfigs/AppConfigs.jsx";
import AppDevices from "./components/AppDevices/AppDevices.jsx";
import AppLogs from "./components/AppLogs/AppLogs.jsx";
import AppSettings from "./components/AppSettings/AppSettings.jsx";
import AppStatus from "./components/AppStatus/AppStatus.jsx";
import AppUsers from "./components/AppUsers/AppUsers.jsx";
import AccessPending from "./components/Auth/AccessPending.jsx";
import Login from "./components/Login/login.jsx";
import Navbar from "./components/Navbar/navbar.jsx";
import { useGetMeQuery } from "./store/slices/apiSlice";

function MainLayout() {
  //const [count, setCount] = useState(0)
  const token = useSelector((state) => state.app.token);

  //const { mode, systemMode } = useColorScheme();
  //console.log(mode); // "system"
  //console.log(systemMode); // "light" | "dark" based on the user's preference.

  const isAuthenticated = useIsAuthenticated();

  // read the logged on user here to gate the layout - RTK Query dedupes the
  // request with the navbar. Skipped until a token exists.
  // session_expired wins: the MSAL hook may lag behind a cleared cache
  const sessionExpired = useSelector((state) => state.app.session_expired);
  const loggedIn = !sessionExpired && (isAuthenticated || Boolean(token));
  const {
    data: me,
    isLoading: meIsLoading,
    isFetching: meIsFetching,
    refetch,
  } = useGetMeQuery(undefined, { skip: !loggedIn });

  if (!loggedIn) return <Login />;

  if (meIsLoading) {
    return (
      <Box
        sx={{
          height: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <CircularProgress />
      </Box>
    );
  }

  if (me?.role?.role === "NoPermission") {
    return (
      <AccessPending user={me} refetch={refetch} isFetching={meIsFetching} />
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

// Only for admins, everybody else is sent to the devices. The backend checks the
// role as well, this only avoids a page full of 403 messages.
function AdminOnly({ children }) {
  const { data: me } = useGetMeQuery();
  if (me?.role?.role !== "Admin") return <Navigate to="/" replace />;
  return children;
}

function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route path="/" element={<AppDevices />} />
        <Route path="/logs" element={<AppLogs />} />
        <Route path="/users" element={<AppUsers />} />
        <Route path="/configs" element={<AppConfigs />} />
        <Route
          path="/status"
          element={
            <AdminOnly>
              <AppStatus />
            </AdminOnly>
          }
        />
        <Route path="/settings" element={<AppSettings />} />
        <Route path="*" element={<AppDevices />} />
      </Route>
    </Routes>
  );
}

export default App;
