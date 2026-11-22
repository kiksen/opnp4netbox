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
  useGetSitesQuery,
} from "../../store/slices/apiSlice.jsx";
import { parseTimestamp } from "../AppDevices/Devices/liveness.js";
import ErrorMessage from "../Message/ErrorMessage.jsx";

const ALL_SITES = "";
const MINUTE_OPTIONS = [1, 5, 15, 60];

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

function StatNumber({ label, value }) {
  return (
    <Box sx={{ minWidth: 110 }}>
      <Typography variant="h4">{value}</Typography>
      <Typography variant="body2">{label}</Typography>
    </Box>
  );
}

function AppStatus() {
  const [siteSlug, setSiteSlug] = useState(ALL_SITES);
  const [minutes, setMinutes] = useState(5);

  const { data: sites } = useGetSitesQuery();

  const { data, error, isError, isFetching, refetch } = useGetDeviceStatsQuery(
    { siteSlug, minutes },
    {
      pollingInterval: 60000,
      skipPollingIfUnfocused: true,
      refetchOnFocus: true,
    },
  );

  if (isError) return <ErrorMessage error={error} />;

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
      <Box
        variant="outlined"
        sx={(theme) => ({
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          overflow: "auto",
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
              value={siteSlug}
              onChange={(event) => setSiteSlug(event.target.value)}
            >
              <MenuItem value={ALL_SITES}>All sites</MenuItem>
              {sites?.map((site) => (
                <MenuItem key={site.id} value={site.slug}>
                  {site.name}
                </MenuItem>
              ))}
            </Select>
          </FormControl>

          <FormControl size="small" sx={{ width: 140 }}>
            <InputLabel id="status-minutes-label">Online within</InputLabel>
            <Select
              labelId="status-minutes-label"
              label="Online within"
              value={minutes}
              onChange={(event) => setMinutes(event.target.value)}
            >
              {MINUTE_OPTIONS.map((option) => (
                <MenuItem key={option} value={option}>
                  {option} min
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
              <StatNumber label="Total" value={data.total} />
              <StatNumber
                label={`Online (${minutes} min)`}
                value={data.online}
              />
              <StatNumber
                label={`Offline (${minutes} min)`}
                value={data.total - data.online}
              />
              <StatNumber label="In fast phase" value={data.fast_phase} />
            </Box>

            <Typography variant="body2" sx={{ mt: 3 }}>
              Online: devices seen in the selected time window. Offline: all
              others. In fast phase: devices that recently had work and call
              back every few seconds, they cause most of the load.
            </Typography>
          </>
        )}
      </Box>
    </Box>
  );
}

export default AppStatus;
