import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import Box from "@mui/material/Box";
import Checkbox from "@mui/material/Checkbox";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import TableSortLabel from "@mui/material/TableSortLabel";
import Tooltip from "@mui/material/Tooltip";
import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import { useGetDevicesQuery } from "../../../store/slices/apiSlice.jsx";
import { setDeviceObj } from "../../../store/slices/appSlice.jsx";
import {
  DEFAULT_LIMITS,
  getLiveness,
  LIVENESS_COLORS,
  LONG_WORK_LIMITS,
  MINUTE,
} from "./liveness.js";
import MultiMenuBar from "./MultiMenuBar.jsx";
import ShowDevice from "./ShowDevice.jsx";
import { onlyXL, WORK_LABELS } from "./ShowDevice.jsx";

// columns available for sorting, in display order
const headCells = [
  { id: "hostname", label: "Hostname", sx: { width: "13%" } },
  { id: "serial_number", label: "Serial", sx: { width: "11%" } },
  { id: "ip_address", label: "IP address", sx: { width: "11%", ...onlyXL } },
  { id: "model_type", label: "Model Type", sx: { width: "16%", ...onlyXL } },
  {
    id: "software_version",
    label: "Version",
    sx: { width: "7%", ...onlyXL },
  },
  { id: "exists_in_netbox", label: "Netbox", sx: { width: "7%" } },
  { id: "work", label: "Workflow", sx: { width: "18%" } },
];

function descendingComparator(a, b, orderBy) {
  const av = a[orderBy];
  const bv = b[orderBy];
  if (bv < av) return -1;
  if (bv > av) return 1;
  return 0;
}

function getComparator(order, orderBy) {
  return order === "desc"
    ? (a, b) => descendingComparator(a, b, orderBy)
    : (a, b) => -descendingComparator(a, b, orderBy);
}

// every word of the search text must appear in one of the searchable fields
function matchesSearch(device, search) {
  const words = search.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (words.length === 0) return true;

  const text = [
    device.hostname,
    device.serial_number,
    device.ip_address,
    device.model_type,
    device.software_version,
    WORK_LABELS[device.work] ?? device.work,
  ]
    .join(" ")
    .toLowerCase();
  return words.every((word) => text.includes(word));
}

const minutes = (ms) => ms / MINUTE;

const LegendLine = ({ color, text }) => (
  <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
    <Box
      component="span"
      sx={{
        width: 10,
        height: 10,
        borderRadius: "50%",
        flexShrink: 0,
        bgcolor: color,
      }}
    />
    {text}
  </Box>
);

const livenessLegend = (
  <Box>
    <LegendLine
      color={LIVENESS_COLORS.ok}
      text={`Last contact up to ${minutes(DEFAULT_LIMITS.late)} min ago`}
    />
    <LegendLine
      color={LIVENESS_COLORS.late}
      text={`${minutes(DEFAULT_LIMITS.late)} to ${minutes(DEFAULT_LIMITS.lost)} min`}
    />
    <LegendLine
      color={LIVENESS_COLORS.lost}
      text={`More than ${minutes(DEFAULT_LIMITS.lost)} min`}
    />
    <Box sx={{ mt: 0.5 }}>
      Firmware update and reload: {minutes(LONG_WORK_LIMITS.late)} /{" "}
      {minutes(LONG_WORK_LIMITS.lost)} min
    </Box>
  </Box>
);

const DeviceList = ({ search = "", livenessFilter = "all" }) => {
  //const deviceObj = useSelector( (state) => state.app.selected_device_obj )
  const siteObj = useSelector((state) => state.app.selected_site_obj);
  const deviceObj = useSelector((state) => state.app.selected_device_obj);
  const dispatch = useDispatch();

  // multi-selection (checkboxes) and column sorting - purely local UI state
  const [selected, setSelected] = useState([]);
  const [order, setOrder] = useState("asc");
  const [orderBy, setOrderBy] = useState("hostname");

  // current time for the liveness colours, refreshed independent of the polling
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 30000);
    return () => clearInterval(timer);
  }, []);

  const { data, error, isError, isSuccess, isFetching, isLoading, refetch } =
    useGetDevicesQuery(siteObj?.slug, {
      skip: !siteObj,
      pollingInterval: 5000,
      skipPollingIfUnfocused: true,
      refetchOnFocus: true,
      refetchOnReconnect: true,
    });
  //console.log("data: ", isSuccess, "  ", data);

  useEffect(() => {
    console.log(isSuccess);
  }, [isSuccess]);

  useEffect(() => {
    // wenn sich die Device-Liste (data) verändert hat, dann das selectierte Objekt neu setzen, dann ist der Lasst_seen timer aktuell
    if (!deviceObj || !data) return;

    const found = data.find((device) => device.id == deviceObj.id);
    if (found) {
      dispatch(setDeviceObj(found));
    }
  }, [data]);

  if (!siteObj) return <>No site selected</>;

  if (data && siteObj && isSuccess && data.length === 0)
    return (
      <>
        <p>No devices found for {siteObj.slug}</p>
      </>
    );

  if (isError && error) {
    let errorMessage =
      error.status + " " + JSON.stringify(error.data?.detail ?? error.error);
    return <div>{errorMessage}</div>;
  }

  if (data && siteObj && isSuccess && data.length > 0) {
    const handleRequestSort = (property) => {
      const isAsc = orderBy === property && order === "asc";
      setOrder(isAsc ? "desc" : "asc");
      setOrderBy(property);
    };

    // filter first, then sort; selection and select-all follow the visible rows
    const filteredData = data.filter(
      (dev) =>
        matchesSearch(dev, search) &&
        (livenessFilter === "all" || getLiveness(dev, now) === livenessFilter),
    );
    const visibleIds = filteredData.map((dev) => dev.id);
    const visibleSelected = selected.filter((id) => visibleIds.includes(id));

    const handleSelectAllClick = (event) => {
      // select all visible devices if "all" was clicked
      setSelected(event.target.checked ? visibleIds : []);
    };

    const handleCheckClick = (id) => {
      // add or remove the selected line to the selected array
      setSelected((prev) =>
        prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
      );
    };

    const sortedData = [...filteredData].sort(getComparator(order, orderBy));

    const device_liste = sortedData.map((dev) => (
      <ShowDevice
        key={dev.id}
        device={dev}
        now={now}
        checked={selected.includes(dev.id)}
        onCheckClick={handleCheckClick}
      />
    ));

    console.log(order, "  ", orderBy);

    return (
      <TableContainer
        sx={{ tableLayout: "fixed", width: "100%", height: "100%" }}
      >
        <MultiMenuBar
          selectedDevices={filteredData.filter((dev) =>
            visibleSelected.includes(dev.id),
          )}
          totalCount={filteredData.length}
          onDone={() => setSelected([])}
        />
        <Table aria-labelledby="tableTitle" stickyHeader>
          {/* Toolbar above is sticky "dense" (48px) at top:0 - push the sticky
              header cells below it instead of overlapping at the same top. */}
          <TableHead sx={{ "& .MuiTableCell-stickyHeader": { top: 48 } }}>
            <TableRow>
              <TableCell padding="checkbox">
                <Checkbox
                  indeterminate={
                    visibleSelected.length > 0 &&
                    visibleSelected.length < visibleIds.length
                  }
                  checked={
                    visibleIds.length > 0 &&
                    visibleSelected.length === visibleIds.length
                  }
                  onChange={handleSelectAllClick}
                />
              </TableCell>
              {headCells.map((headCell) => (
                <TableCell key={headCell.id} sx={headCell.sx}>
                  <Box sx={{ display: "flex", alignItems: "center" }}>
                    <TableSortLabel
                      active={orderBy === headCell.id}
                      direction={orderBy === headCell.id ? order : "asc"}
                      onClick={() => handleRequestSort(headCell.id)}
                    >
                      {headCell.label}
                    </TableSortLabel>
                    {headCell.id === "hostname" && (
                      <Tooltip title={livenessLegend}>
                        <InfoOutlinedIcon
                          fontSize="small"
                          color="action"
                          sx={{ ml: 0.5, flexShrink: 0 }}
                        />
                      </Tooltip>
                    )}
                  </Box>
                </TableCell>
              ))}
              <TableCell></TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {device_liste.length === 0 && (
              <TableRow>
                <TableCell colSpan={headCells.length + 2}>
                  {search
                    ? `No devices match "${search}"`
                    : "No devices match the status filter"}
                </TableCell>
              </TableRow>
            )}
            {device_liste}
          </TableBody>
        </Table>
      </TableContainer>
    );
  }

  return null;
};

export default DeviceList;
