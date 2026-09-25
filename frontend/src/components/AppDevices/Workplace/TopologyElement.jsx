import Box from "@mui/material/Box";
import Divider from "@mui/material/Divider";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";

const LABELS = {
  interface: "Interface",
  macAddress: "MAC Address",
  deviceName: "Device Name",
  platform: "Platform",
  version: "Version",
  model_type: "Model",
  hw_version: "HW Version",
  serial_number: "Serial Number",
};

const REMOTE_FIELDS = [
  "interface",
  "macAddress",
  "deviceName",
  "platform",
  "version",
  "model_type",
  "hw_version",
  "serial_number",
];

function RemoteBlock({ remote }) {
  return (
    <Box
      sx={{
        p: 2,
        // borderLeft: "1px solid #1565c0",
        pl: 6,
        mb: 1,
      }}
    >
      <Stack spacing={0.5}>
        {REMOTE_FIELDS.filter((field) => remote[field] != null).map((field) => (
          <Typography key={field} variant="body2">
            <strong>{LABELS[field] ?? field}:</strong>{" "}
            {typeof remote[field] === "string" && remote[field].includes("\n")
              ? remote[field]
                  .split("\n")
                  .map((line, i) => <div key={i}>{line}</div>)
              : remote[field]}
          </Typography>
        ))}
      </Stack>
    </Box>
  );
}

function TopologyElement({ element }) {
  if (!element) return null;

  const { local, remotes } = element;

  return (
    <Box sx={{ mb: 3 }}>
      <Box
        sx={{
          p: 2,
          borderLeft: "6px solid #2e7d32",
          mb: 1,
        }}
      >
        <Typography variant="h6" sx={{ color: "#2e7d32" }}>
          {local.interface}
        </Typography>
      </Box>
      <Stack spacing={1}>
        {remotes.map((remote, index) => (
          <RemoteBlock key={index} remote={remote} />
        ))}
      </Stack>
      <Divider sx={{ mt: 2 }} />
    </Box>
  );
}

export default TopologyElement;
