import CheckCircleOutlinedIcon from "@mui/icons-material/CheckCircleOutlined";
import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import WarningAmberIcon from "@mui/icons-material/WarningAmber";
import Box from "@mui/material/Box";
import Tooltip from "@mui/material/Tooltip";

// version text followed by a small icon, the tooltip explains the icon
function VersionWithIcon({ version, icon, color, tooltip }) {
  return (
    <Tooltip title={tooltip}>
      <Box
        component="span"
        sx={{
          color,
          display: "inline-flex",
          alignItems: "center",
          gap: 0.5,
        }}
      >
        {version}
        {icon}
      </Box>
    </Tooltip>
  );
}

// software version of a device. Only a deviation is loud (red). ok and a
// missing target version get a quiet icon, colour is never the only signal.
function VersionStatus({ device }) {
  const version = device.software_version ? device.software_version : "0.0";

  if (device.version_status === "outdated") {
    return (
      <VersionWithIcon
        version={version}
        icon={<WarningAmberIcon fontSize="inherit" />}
        color="error.main"
        tooltip={`Outdated. Target version: ${device.target_version}, installed: ${version}`}
      />
    );
  }

  if (device.version_status === "ok") {
    return (
      <VersionWithIcon
        version={version}
        icon={<CheckCircleOutlinedIcon fontSize="inherit" />}
        color="text.secondary"
        tooltip="Matches the target version"
      />
    );
  }

  if (!device.target_version) {
    return (
      <VersionWithIcon
        version={version}
        icon={<InfoOutlinedIcon fontSize="inherit" />}
        color="text.secondary"
        tooltip="No target version configured for this model"
      />
    );
  }

  // target version exists, but the device has not reported its version yet
  return <>{version}</>;
}

export default VersionStatus;
