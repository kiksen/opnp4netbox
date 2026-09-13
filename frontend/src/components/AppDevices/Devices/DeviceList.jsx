import * as React from "react";

import Checkbox from "@mui/material/Checkbox";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import TableSortLabel from "@mui/material/TableSortLabel";
import Paper from "@mui/material/Paper";
import ShowDevice from "./ShowDevice.jsx";
import { onlyXL } from "./ShowDevice.jsx";
import MultiMenuBar from "./MultiMenuBar.jsx";
import { useEffect, useState } from "react";

import { useGetDevicesQuery } from "../../../store/slices/apiSlice.jsx";
import { useSelector, useDispatch } from "react-redux";
import { setDeviceObj } from "../../../store/slices/appSlice.jsx";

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

const DeviceList = () => {
  const [hover, setHover] = useState(false);
  //const deviceObj = useSelector( (state) => state.app.selected_device_obj )
  const siteObj = useSelector((state) => state.app.selected_site_obj);
  const deviceObj = useSelector((state) => state.app.selected_device_obj);
  const dispatch = useDispatch();

  // multi-selection (checkboxes) and column sorting - purely local UI state
  const [selected, setSelected] = useState([]);
  const [order, setOrder] = useState("asc");
  const [orderBy, setOrderBy] = useState("hostname");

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
    if (!deviceObj) return;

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
    let errorMessage = error.status + " " + JSON.stringify(error.data.detail);
    return <div>{errorMessage}</div>;
  }

  if (data && siteObj && isSuccess && data.length > 0) {
    const handleRequestSort = (property) => {
      const isAsc = orderBy === property && order === "asc";
      setOrder(isAsc ? "desc" : "asc");
      setOrderBy(property);
    };

    const handleSelectAllClick = (event) => {
      // write a list of device ids to the sected list if "all" was clicked
      setSelected(event.target.checked ? data.map((dev) => dev.id) : []);
    };

    const handleCheckClick = (id) => {
      // add or remove the selected line to the selected array
      setSelected((prev) =>
        prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
      );
    };

    const sortedData = [...data].sort(getComparator(order, orderBy));

    const device_liste = sortedData.map((dev) => (
      <ShowDevice
        key={dev.id}
        device={dev}
        checked={selected.includes(dev.id)}
        onCheckClick={handleCheckClick}
      />
    ));

    console.log(order, "  ", orderBy);

    return (
      <TableContainer
        sx={{ tableLayout: "fixed", width: "100%", height: "100%" }}
      >
        <MultiMenuBar selected={selected} onDone={() => setSelected([])} />
        <Table aria-labelledby="tableTitle" stickyHeader>
          {/* Toolbar above is sticky "dense" (48px) at top:0 - push the sticky
              header cells below it instead of overlapping at the same top. */}
          <TableHead sx={{ "& .MuiTableCell-stickyHeader": { top: 48 } }}>
            <TableRow>
              <TableCell padding="checkbox">
                <Checkbox
                  indeterminate={
                    selected.length > 0 && selected.length < data.length
                  }
                  checked={data.length > 0 && selected.length === data.length}
                  onChange={handleSelectAllClick}
                />
              </TableCell>
              {headCells.map((headCell) => (
                <TableCell key={headCell.id} sx={headCell.sx}>
                  <TableSortLabel
                    active={orderBy === headCell.id}
                    direction={orderBy === headCell.id ? order : "asc"}
                    onClick={() => handleRequestSort(headCell.id)}
                  >
                    {headCell.label}
                  </TableSortLabel>
                </TableCell>
              ))}
              <TableCell></TableCell>
            </TableRow>
          </TableHead>
          <TableBody>{device_liste}</TableBody>
        </Table>
      </TableContainer>
    );
  }

  return null;
};

export default DeviceList;
