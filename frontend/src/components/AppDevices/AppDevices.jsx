import Typography from "@mui/material/Typography";

import { useDispatch, useSelector } from "react-redux";
//import { setToken } from "./../../store/slices/appSlice.jsx";

import Box from "@mui/material/Box";

import { useColorScheme, useTheme } from "@mui/material/styles";
import DeviceList from "./Devices/DeviceList.jsx";
import SiteList from "./Sites/SiteList.jsx";
import Workplace from "./Workplace/Workplace.jsx";
import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import { useEffect } from "react";

function AppDevices() {
  const theme = useTheme();

  return (
    <>
      {/* Spalte 1  -> hatte mal               justifyContent: "flex-start" */}
      <Box
        variant="outlined"
        sx={{
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          overflow: "auto",
          flex: {
            xs: "1 1 auto",
            md: "0.5 1 0",
          },
          m: 2,
          p: 2,
        }}
      >
        <SiteList />
      </Box>

      <Box
        variant="outlined"
        sx={(theme) => ({
          overflow: "auto",
          flex: { xs: "1 1 auto", md: "2.5 1 0" },
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          display: "flex",
          m: 2,
          p: 2,
        })}
      >
        <DeviceList />
      </Box>

      {/* Spalte 3 - flex 2 1 0 -> Flex-Grow: 2 / Flex-Shring:1, / Flex-Basis: 0 */}
      <Box
        // variant="outlined"
        sx={(theme) => ({
          overflow: "auto",
          flex: { xs: "1 1 auto", md: "2 1 0" },
          // border: "1px solid",
          // borderColor: theme.palette.divider,
          // borderRadius: 2,

          pr: 2,
          pl: 2,
          // m: 2,
          // p: 2,
        })}
      >
        <Workplace />
      </Box>
      {/* Ende Hauptbereich der drei Spalten */}
    </>
  );
}

export default AppDevices;
