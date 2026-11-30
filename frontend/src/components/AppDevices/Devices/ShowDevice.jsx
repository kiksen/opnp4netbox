import AutorenewRoundedIcon from "@mui/icons-material/AutorenewRounded";
import CheckIcon from "@mui/icons-material/Check";
import CloseIcon from "@mui/icons-material/Close";
import ErrorOutlinedIcon from "@mui/icons-material/ErrorOutlined";
import HotelIcon from "@mui/icons-material/Hotel";
import KeyIcon from "@mui/icons-material/Key";
import Box from "@mui/material/Box";
import Checkbox from "@mui/material/Checkbox";
import Chip from "@mui/material/Chip";
import { alpha } from "@mui/material/styles";
import TableCell from "@mui/material/TableCell";
import TableRow from "@mui/material/TableRow";
import Tooltip from "@mui/material/Tooltip";
import { useDispatch, useSelector } from "react-redux";

import { setDeviceObj } from "../../../store/slices/appSlice.jsx";
import { formatAge, getLiveness, LIVENESS_COLORS } from "./liveness.js";
import LongMenu from "./Menu.jsx";
import VersionStatus from "./VersionStatus.jsx";

// used for the sx property to not show some columns of the device liste only on xl screens
export const onlyXL = {
  display: { xs: "none", xl: "table-cell" },
};

// Work labels are used to display the chip in a device row
export const WORK_LABELS = {
  DEVICEINFO: "Get device info",
  IMAGE: "Send firmware",
  NETBOX_CONFIG: "Apply NetBox configuration",
  DEFAULT_CONFIG: "Apply configuration",
  RELOAD: "Reload device",
  BACKOFF: "BACKOFF",
  BYE: "Bye",
  TERMINATE: "Terminate pnp",
  EXEC: "get show cdp",
  TOPOLOGY: "get topology",
  GET_RUNNING: "get running",
  WRITE_MEM: "write memory",
  WRITE_ERASE: "write erase",
  TOKEN_AUTH: "token auth",
  DEVICE_AUTH: "device auth",
  CERT_INSTALL: "install certificate",
  CERT_REMOVE: "remove certificate",
  SH_STACK: "show stack info",
  SH_TRUSTPOINTS: "show trustpoints",
  SHOW_STARTUP: "show startup-config",
  SHOW_LOG: "show logging",
  SET_STACK_PRIO: "set stack priority",
};

const WORK_COLORS = {
  DEVICEINFO: "success",
  TOPOLOGY: "success",
  SH_STACK: "success",
  SH_TRUSTPOINTS: "success",
  SHOW_LOG: "success",
  IMAGE: "warning",
  DEFAULT_CONFIG: "primary",
  NETBOX_CONFIG: "primary",
  BACKOFF: "action",
  BYE: "primary",
  RELOAD: "warning",
  CERT_INSTALL: "info",
  CERT_REMOVE: "info",
  TOKEN_AUTH: "secondary",
  DEVICE_AUTH: "secondary",
};

const AUTH_WORKS = ["TOKEN_AUTH", "DEVICE_AUTH"];

const row_tint = (liveness) => {
  if (liveness === "ok") return undefined;
  const color = LIVENESS_COLORS[liveness];
  return (theme) => alpha(theme.palette[color.split(".")[0]].main, 0.08);
};

const LivenessDot = ({ device, now, liveness }) => (
  <Tooltip title={formatAge(device, now)}>
    <Box
      component="span"
      sx={{
        display: "inline-block",
        width: 10,
        height: 10,
        borderRadius: "50%",
        mr: 1,
        flexShrink: 0,
        bgcolor: LIVENESS_COLORS[liveness],
      }}
    />
  </Tooltip>
);

const ShowDevice = ({ device, now, checked = false, onCheckClick }) => {
  /* Shows one device table entry */

  const liveness = getLiveness(device, now);

  const deviceObj = useSelector((state) => state.app.selected_device_obj);

  const dispatch = useDispatch();

  const handleClickTableLine = () => {
    dispatch(setDeviceObj(device));
  };

  const flow = device.flow_run;
  const entries = flow?.entries ?? [];
  // current step = first step still to do (same rule as FlowRun.current in the backend)
  const current_index = entries.findIndex((e) =>
    ["PENDING", "RUNNING"].includes(e.status),
  );
  const failed_entry = entries.find((e) => e.status === "FAILED");
  const flow_failed = flow?.status === "FAILED";

  const work_label = (work) => WORK_LABELS[work] ?? work;

  let current_work = work_label(device.work);
  if (flow_failed && failed_entry) {
    current_work = `Failed: ${work_label(failed_entry.work)}`;
  } else if (current_index >= 0 && entries.length > 1) {
    current_work = `${current_work} (${current_index + 1}/${entries.length})`;
  }

  // auth works get a key icon in the label, the chip icon slot shows the work status
  const chip_label = AUTH_WORKS.includes(device.work) ? (
    <Box
      component="span"
      sx={{ display: "inline-flex", alignItems: "center", gap: 0.5 }}
    >
      <KeyIcon sx={{ fontSize: 16 }} />
      {current_work}
    </Box>
  ) : (
    current_work
  );

  const status_tooltip = (
    <Box>
      <div>
        {device.work_status === "WORKING"
          ? "Device is processing work"
          : "Waiting for device to pick up work"}
      </div>
      {flow && (
        <>
          <div>
            Flow {flow.name}: {flow.status}
          </div>
          {entries.map((e) => (
            <div key={e.id}>
              {e.position + 1}. {work_label(e.work)}: {e.status}
            </div>
          ))}
        </>
      )}
    </Box>
  );

  //console.log(device);
  return (
    <>
      <TableRow
        key={device.id}
        selected={device.id === deviceObj?.id}
        hover
        onClick={handleClickTableLine}
        sx={{ bgcolor: row_tint(liveness) }}
      >
        <TableCell
          padding="checkbox"
          onClick={(event) => event.stopPropagation()}
        >
          <Checkbox
            checked={checked}
            onChange={() => onCheckClick?.(device.id)}
          />
        </TableCell>
        <TableCell className="devices_column">
          <Box sx={{ display: "flex", alignItems: "center" }}>
            <LivenessDot device={device} now={now} liveness={liveness} />
            {device.hostname}
          </Box>
        </TableCell>
        <TableCell className="devices_column">{device.serial_number}</TableCell>
        <TableCell className="devices_column" sx={onlyXL}>
          {device.ip_address}
        </TableCell>
        <TableCell className="devices_column" sx={onlyXL}>
          {device.model_type}
        </TableCell>

        <TableCell className="devices_column" sx={onlyXL}>
          <VersionStatus device={device} />
        </TableCell>
        <TableCell>
          {device.exists_in_netbox ? (
            <Tooltip title="Exists in netbox">
              <CheckIcon color="success" />
            </Tooltip>
          ) : (
            <Tooltip title="Doesn't exist in netbox!">
              <CloseIcon color="disabled" />
            </Tooltip>
          )}
        </TableCell>
        {/* https://mui.com/material-ui/icons/#SvgIconsColor.js */}
        <TableCell>
          <Tooltip title={status_tooltip}>
            <Chip
              variant="filled"
              size="medium"
              label={chip_label}
              icon={
                flow_failed ? (
                  <ErrorOutlinedIcon />
                ) : device.work_status === "WORKING" ? (
                  <AutorenewRoundedIcon />
                ) : (
                  <HotelIcon />
                )
              }
              color={flow_failed ? "error" : WORK_COLORS[device.work]}
            />
          </Tooltip>
        </TableCell>

        <TableCell>
          <LongMenu />
        </TableCell>
      </TableRow>
    </>
  );
};

export default ShowDevice;
