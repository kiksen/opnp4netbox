import AutorenewRoundedIcon from "@mui/icons-material/AutorenewRounded";
import CheckIcon from "@mui/icons-material/Check";
import CloseIcon from "@mui/icons-material/Close";
import HotelIcon from "@mui/icons-material/Hotel";
import KeyIcon from "@mui/icons-material/Key";
import Box from "@mui/material/Box";
import Checkbox from "@mui/material/Checkbox";
import Chip from "@mui/material/Chip";
import TableCell from "@mui/material/TableCell";
import TableRow from "@mui/material/TableRow";
import Tooltip from "@mui/material/Tooltip";
import { useDispatch, useSelector } from "react-redux";

import { setDeviceObj } from "../../../store/slices/appSlice.jsx";
import LongMenu from "./Menu.jsx";

// used for the sx property to not show some columns of the device liste only on xl screens
export const onlyXL = {
  display: { xs: "none", xl: "table-cell" },
};

const ShowDevice = ({ device, checked = false, onCheckClick }) => {
  /* Shows one device table entry */

  const deviceObj = useSelector((state) => state.app.selected_device_obj);

  const dispatch = useDispatch();

  const date = new Date(device.last_seen.slice(0, 23)); // Entfernt die überschüssigen Mikrosekunden

  const datePart = date.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
  });
  const timePart = date.toLocaleTimeString("de-DE", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  const handleClickTableLine = () => {
    dispatch(setDeviceObj(device));
  };

  let current_work = device.work;
  switch (current_work) {
    case "DEVICEINFO":
      current_work = "Get device info!";
      break;

    case "IMAGE":
      current_work = "Send firmware";
      break;
    case "NETBOX_CONFIG":
      current_work = "Send netbox config";
      break;
    case "DEFAULT_CONFIG":
      current_work = "Send default config";
      break;
    case "RELOAD":
      current_work = "Reload device!";
      break;
    case "BACKOFF":
      current_work = "BACKOFF";
      break;
    case "BYE":
      current_work = "Bye!";
      break;
    case "TERMINATE":
      current_work = "Terminate pnp!";
      break;
    case "EXEC":
      current_work = "get show cdp!";
      break;
    case "TOPOLOGY":
      current_work = "get topology!";
      break;
    case "GET_RUNNING":
      current_work = "get running!";
      break;
    case "WRITE_MEM":
      current_work = "write memory!";
      break;
    case "WRITE_ERASE":
      current_work = "write erase!";
      break;
    case "TOKEN_AUTH":
      current_work = "token auth";
      break;
    case "DEVICE_AUTH":
      current_work = "device auth";
      break;
    default:
      current_work = "work not found!";
  }

  // auth works get a key icon in the label, the chip icon slot shows the work status
  const AUTH_WORKS = ["TOKEN_AUTH", "DEVICE_AUTH"];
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
  //console.log(device);
  return (
    <>
      <TableRow
        key={device.id}
        selected={device.id === deviceObj?.id}
        hover
        onClick={handleClickTableLine}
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
        <TableCell className="devices_column">{device.hostname}</TableCell>
        <TableCell className="devices_column">{device.serial_number}</TableCell>
        <TableCell className="devices_column" sx={onlyXL}>
          {device.ip_address}
        </TableCell>
        <TableCell className="devices_column" sx={onlyXL}>
          {device.model_type}
        </TableCell>

        <TableCell className="devices_column" sx={onlyXL}>
          {device.software_version ? device.software_version : "0.0"}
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
          <Chip
            variant="filled"
            size="medium"
            label={chip_label}
            icon={
              {
                ["WAITING"]: (
                  <Tooltip title="Waiting for device to pick up work">
                    <HotelIcon />
                  </Tooltip>
                ),
                ["WORKING"]: (
                  <Tooltip title="Device is processing work">
                    <AutorenewRoundedIcon />
                  </Tooltip>
                ),
              }[device.work_status]
            }
            color={
              {
                ["DEVICEINFO"]: "success",
                ["TOPOLOGY"]: "success",
                ["IMAGE"]: "warning",
                ["DEFAULT_CONFIG"]: "primary",
                ["NETBOX_CONFIG"]: "primary",
                ["BACKOFF"]: "action",
                ["BYE"]: "primary",
                ["RELOAD"]: "warning",
                ["TOKEN_AUTH"]: "secondary",
                ["DEVICE_AUTH"]: "secondary",
              }[device.work]
            }
          />
        </TableCell>

        {/* <TableCell>
          {device.work_status == "WAITING" ? (
            <HotelIcon />
          ) : (
            <AutorenewRoundedIcon />
          )}
        </TableCell> */}

        <TableCell>
          <LongMenu />
        </TableCell>
      </TableRow>
    </>
  );
};

export default ShowDevice;
