import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import Tab from "@mui/material/Tab";
import Tabs from "@mui/material/Tabs";
import { useState } from "react";

import DownloadLogs from "./DownloadLogs";
import SystemLogList from "./SystemLogList";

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
        <Tab label="System Log" />
        <Tab label="Downloads" />
        <Tab label="XML dumps" />
      </Tabs>

      {tab === 0 && (
        <Box
          variant="outlined"
          sx={{
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 2,
            overflow: "auto",
            flex: { xs: "1 1 auto", md: "2.5 1 0" },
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
            m: 2,
            p: 2,
          }}
        >
          <DownloadLogs download_path={"logfiles"} />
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
          <DownloadLogs download_path={"xmldumps"} />
        </Box>
      )}
    </Box>
  );
}

export default AppLogs;
