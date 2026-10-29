import WarningAmberIcon from "@mui/icons-material/WarningAmber";
import Box from "@mui/material/Box";
import Tooltip from "@mui/material/Tooltip";

// software version of a device. Only a deviation gets a colour - ok and
// unknown stay neutral, colour is never the only signal (icon + tooltip).
function VersionStatus({ device }) {
  const version = device.software_version ? device.software_version : "0.0";

  if (device.version_status !== "outdated") return <>{version}</>;

  return (
    <Tooltip
      title={`Outdated! Target version: ${device.target_version}, installed: ${version}`}
    >
      <Box
        component="span"
        sx={{
          color: "error.main",
          display: "inline-flex",
          alignItems: "center",
          gap: 0.5,
        }}
      >
        {version}
        <WarningAmberIcon fontSize="inherit" />
      </Box>
    </Tooltip>
  );
}

export default VersionStatus;
