import Box from "@mui/material/Box";
import Tab from "@mui/material/Tab";
import Tabs from "@mui/material/Tabs";
import { useState } from "react";

import DeviceStatus from "./DeviceStatus.jsx";
import DeviceTypes from "./DeviceTypes.jsx";
import FindButton from "./FindButton.jsx";
import FullConfig from "./FullConfig.jsx";
import IpFilter from "./IpFilter.jsx";
import SyncButton from "./SyncButton.jsx";
import TrustedCas from "./TrustedCas.jsx";

function AppSettings() {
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
      <Tabs
        value={tab}
        onChange={(event, newValue) => setTab(newValue)}
        variant="scrollable"
        scrollButtons="auto"
      >
        <Tab label="Sites" />
        <Tab label="Configuration" />
        <Tab label="Device Types" />
        <Tab label="Certs" />
        <Tab label="IP Filter" />
        <Tab label="Status" />
      </Tabs>

      <Box sx={{ flex: 1, minHeight: 0, overflow: "auto" }}>
        {tab === 0 && (
          <>
            <SyncButton />
            <FindButton />
          </>
        )}
        {tab === 1 && <FullConfig />}
        {tab === 2 && <DeviceTypes />}
        {tab === 3 && <TrustedCas />}
        {tab === 4 && <IpFilter />}
        {tab === 5 && <DeviceStatus />}
      </Box>
    </Box>
  );
}

export default AppSettings;
