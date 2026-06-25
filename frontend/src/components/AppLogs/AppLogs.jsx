import Box from "@mui/material/Box";
import Tabs from "@mui/material/Tabs";
import Tab from "@mui/material/Tab";
import { useTheme } from "@mui/material/styles";
import { useState } from "react";
import SystemLogList from "./SystemLogList";
import PnpLogList from "./PnpLogList";
import DownloadLogs from "./DownloadLogs";

function AppLogs() {
  const theme = useTheme();
  const [tab, setTab] = useState(0);

  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "column",
        flex: 1,
        minHeight: 0,
        width: "100%",
      }}
    >
      <Tabs value={tab} onChange={(event, newValue) => setTab(newValue)}>
        <Tab label="System Logs" />
        <Tab label="PnP Logs" />
        <Tab label="Download Files" />
      </Tabs>

      {tab === 0 && (
        <Box
          variant="outlined"
          sx={{
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 2,
            overflow: "auto",
            flex: 1,
            m: 2,
            p: 2,
          }}
        >
          <SystemLogList />
        </Box>
      )}

      {tab === 1 && (
        <Box
          variant="outlined"
          sx={{
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 2,
            overflow: "auto",
            flex: 1,
            m: 2,
            p: 2,
          }}
        >
          <PnpLogList />
        </Box>
      )}

      {tab === 2 && (
        <Box
          variant="outlined"
          sx={{
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 2,
            overflow: "auto",
            m: 2,
            p: 2,
          }}
        >
          <DownloadLogs />
        </Box>
      )}
    </Box>
  );
}

export default AppLogs;
