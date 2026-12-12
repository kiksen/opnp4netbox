import Box from "@mui/material/Box";
import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";

import { LIVENESS_COLORS } from "./liveness.js";

// "all" or one of the liveness states, see getLiveness()
const statusOptions = [
  { label: "All", value: "all" },
  { label: "Online", value: "ok" },
  { label: "Late", value: "late" },
  { label: "Offline", value: "lost" },
];

// Status filter next to the search box, the filtering itself happens in DeviceList
const DeviceStatusFilter = ({ value, onChange }) => (
  <ToggleButtonGroup
    exclusive
    size="small"
    value={value}
    // ignore a click on the active button, which would deselect it (null)
    onChange={(_, next) => next && onChange(next)}
    aria-label="Filter by device status"
  >
    {statusOptions.map((option) => (
      <ToggleButton key={option.value} value={option.value}>
        {option.value !== "all" && (
          <Box
            component="span"
            sx={{
              width: 10,
              height: 10,
              mr: 0.75,
              borderRadius: "50%",
              bgcolor: LIVENESS_COLORS[option.value],
            }}
          />
        )}
        {option.label}
      </ToggleButton>
    ))}
  </ToggleButtonGroup>
);

export default DeviceStatusFilter;
