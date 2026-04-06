import Typography from "@mui/material/Typography";

import { useDispatch, useSelector } from "react-redux";

import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import { useEffect } from "react";
import SystemLogList from "./SystemLogList";
function AppLogs() {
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
        Logs Baby!
      </Box>

      <Box
        variant="outlined"
        sx={(theme) => ({
          overflow: "auto",
          flex: { xs: "1 1 auto", md: "2.5 1 0" },
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          m: 2,
          p: 2,
        })}
      >
        <SystemLogList />
      </Box>

      {/* Ende Hauptbereich der drei Spalten */}
    </>
  );
}

export default AppLogs;
