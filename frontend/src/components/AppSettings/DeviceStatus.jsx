import RefreshIcon from "@mui/icons-material/Refresh";
import Box from "@mui/material/Box";
import FormControl from "@mui/material/FormControl";
import IconButton from "@mui/material/IconButton";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import Select from "@mui/material/Select";
import Typography from "@mui/material/Typography";
import { useState } from "react";

import {
  useGetDeviceStatsQuery,
  useGetMeQuery,
  useGetSitesQuery,
} from "../../store/slices/apiSlice.jsx";
import {
  LIVENESS_COLORS,
  parseTimestamp,
} from "../AppDevices/Devices/liveness.js";
import ErrorMessage from "../Message/ErrorMessage.jsx";

const ALL_SITES = "";

function formatDateTime(value) {
  const date = parseTimestamp(value);
  const datePart = date.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
  });
  const timePart = date.toLocaleTimeString("de-DE", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
  return `${datePart} ${timePart}`;
}

function StatNumber({ label, value, color }) {
  return (
    <Box sx={{ minWidth: 110 }}>
      <Typography variant="h4" sx={{ color }}>
        {value}
      </Typography>
      <Typography variant="body2">{label}</Typography>
    </Box>
  );
}

function DeviceStatus() {
  const [siteSlug, setSiteSlug] = useState(null);

  const { data: me } = useGetMeQuery();
  const { data: sites } = useGetSitesQuery();
  const isAdmin = me?.role?.role === "Admin";

  // admins start with all sites, everybody else with the first site
  const selected = siteSlug ?? (isAdmin ? ALL_SITES : sites?.[0]?.slug);

  const { data, error, isError, isFetching, refetch } = useGetDeviceStatsQuery(
    selected,
    {
      skip: !me || selected === undefined,
      pollingInterval: 60000,
      skipPollingIfUnfocused: true,
      refetchOnFocus: true,
    },
  );

  if (isError) return <ErrorMessage error={error} />;

  return (
    <Box
      variant="outlined"
      sx={(theme) => ({
        border: "1px solid",
        borderColor: theme.palette.divider,
        borderRadius: 2,
        m: 2,
        p: 2,
      })}
    >
      <Box sx={{ display: "flex", alignItems: "center", gap: 2, mb: 3 }}>
        <FormControl size="small" sx={{ width: 280 }}>
          <InputLabel id="status-site-label">Site</InputLabel>
          <Select
            labelId="status-site-label"
            label="Site"
            value={selected ?? ""}
            onChange={(event) => setSiteSlug(event.target.value)}
          >
            {isAdmin && <MenuItem value={ALL_SITES}>All sites</MenuItem>}
            {sites?.map((site) => (
              <MenuItem key={site.id} value={site.slug}>
                {site.name}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        <IconButton
          aria-label="Refresh"
          onClick={refetch}
          disabled={isFetching}
        >
          <RefreshIcon />
        </IconButton>

        {data && (
          <Typography variant="body2">
            Updated {formatDateTime(data.generated_at)}
          </Typography>
        )}
      </Box>

      {data && (
        <>
          <Box sx={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            <StatNumber
              label="Online"
              value={data.online}
              color={LIVENESS_COLORS.ok}
            />
            <StatNumber
              label="Late"
              value={data.late}
              color={LIVENESS_COLORS.late}
            />
            <StatNumber
              label="Lost"
              value={data.lost}
              color={LIVENESS_COLORS.lost}
            />
            <StatNumber label="Total" value={data.total} />
            <StatNumber label="In fast phase" value={data.fast_phase} />
          </Box>

          <Typography variant="body2" sx={{ mt: 3 }}>
            Online: seen in the last 3 minutes. Late: 3 to 5 minutes ago. Lost:
            more than 5 minutes ago. In fast phase: devices that recently had
            work and call back every few seconds, they cause most of the load.
          </Typography>
        </>
      )}
    </Box>
  );
}

export default DeviceStatus;
