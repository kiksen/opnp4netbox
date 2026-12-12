import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import { useState } from "react";

import DeviceList from "./Devices/DeviceList.jsx";
import DeviceSearch from "./Devices/DeviceSearch.jsx";
import DeviceStatusFilter from "./Devices/DeviceStatusFilter.jsx";
import SiteSelect from "./Sites/SiteSelect.jsx";
import Workplace from "./Workplace/Workplace.jsx";

function AppDevices() {
  const theme = useTheme();
  const [search, setSearch] = useState("");
  // "all" or one of the liveness states "ok", "late", "lost"
  const [livenessFilter, setLivenessFilter] = useState("all");

  return (
    <>
      {/* Spalte 1: Site-Auswahl + Devices - flex 3 1 0 -> Flex-Grow: 3 / Flex-Shrink: 1 / Flex-Basis: 0 */}
      <Box
        variant="outlined"
        sx={{
          flex: { xs: "1 1 auto", md: "3 1 0" },
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          display: "flex",
          flexDirection: "column",
          minHeight: 0,
          m: 2,
          p: 2,
        }}
      >
        <Box
          sx={{
            flexShrink: 0,
            mb: 2,
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: 2,
          }}
        >
          <SiteSelect />
          <DeviceSearch value={search} onChange={setSearch} />
          <DeviceStatusFilter
            value={livenessFilter}
            onChange={setLivenessFilter}
          />
        </Box>
        {/* The border makes the action bar and the table one card */}
        <Box
          sx={{
            flex: "1 1 auto",
            minHeight: 0,
            overflow: "auto",
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 1,
          }}
        >
          <DeviceList search={search} livenessFilter={livenessFilter} />
        </Box>
      </Box>

      {/* Spalte 2: Workplace */}
      <Box
        // variant="outlined"
        sx={(theme) => ({
          // Spalte selbst scrollt nicht mehr - das übernimmt das Tab-Panel,
          // damit der Output-Tab die volle Höhe einnehmen kann.
          overflow: "hidden",
          display: "flex",
          flexDirection: "column",
          minHeight: 0,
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
      {/* Ende Hauptbereich der zwei Spalten */}
    </>
  );
}

export default AppDevices;
