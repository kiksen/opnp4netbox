import * as React from "react";

import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Paper from "@mui/material/Paper";
import Button from "@mui/material/Button";

import FilterAltIcon from "@mui/icons-material/FilterAlt";
import SearchIcon from "@mui/icons-material/Search";
import ArrowDropDownIcon from "@mui/icons-material/ArrowDropDown";
import CheckRoundedIcon from "@mui/icons-material/CheckRounded";
import BlockIcon from "@mui/icons-material/Block";
import AutorenewRoundedIcon from "@mui/icons-material/AutorenewRounded";
import KeyboardArrowRightIcon from "@mui/icons-material/KeyboardArrowRight";
import KeyboardArrowLeftIcon from "@mui/icons-material/KeyboardArrowLeft";
import MoreHorizRoundedIcon from "@mui/icons-material/MoreHorizRounded";

import ShowDevice from "./ShowDevice.jsx";

import { useEffect, useState } from "react";

import { useGetDevicesQuery } from "../../../store/slices/apiSlice.jsx";
import { useSelector, useDispatch } from "react-redux";
import { setDeviceObj } from "../../../store/slices/appSlice.jsx";

const DeviceList = () => {
  const [hover, setHover] = useState(false);
  //const deviceObj = useSelector( (state) => state.app.selected_device_obj )
  const siteObj = useSelector((state) => state.app.selected_site_obj);
  const deviceObj = useSelector((state) => state.app.selected_device_obj);
  const dispatch = useDispatch();

  const { data, error, isError, isSuccess, isFetching, isLoading, refetch } =
    useGetDevicesQuery(siteObj?.slug, {
      skip: !siteObj,
      pollingInterval: 3500,
      skipPollingIfUnfocused: true,
      refetchOnFocus: true,
      refetchOnReconnect: true,
    });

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
    //console.log(error.data.detail);
    let errorMessage = error.status + " " + JSON.stringify(error.data.detail);
    //console.log("---" + errorMessage);
    return <div>{errorMessage}</div>;
  }

  if (data && siteObj && isSuccess && data.length > 0) {
    const device_liste = data.map((dev) => (
      <ShowDevice key={dev.id} device={dev} />
    ));

    // sx={{
    //   "--TableCell-headBackground": "var(--joy-palette-background-level1)",
    //   "--Table-headerUnderlineTableCellickness": "1px",
    //   "--TableRow-hoverBackground": "var(--joy-palette-background-level1)",
    //   "--TableCell-paddingY": "4px",
    //   "--TableCell-paddingX": "8px",
    // }}

    return (
      <Table
        aria-labelledby="tableTitle"
        stickyHeader
        sx={{ tableLayout: "fixed", width: "100%" }}
      >
        <TableHead>
          <TableRow>
            <TableCell sx={{ width: "15%" }}>Hostname</TableCell>
            <TableCell sx={{ width: "12%" }}>Serial</TableCell>
            <TableCell sx={{ width: "12%" }}>IP address</TableCell>
            <TableCell sx={{ width: "18%" }}>Model Type</TableCell>
            <TableCell sx={{ width: "8%" }}>Version</TableCell>
            <TableCell sx={{ width: "8%" }}>Netbox</TableCell>
            <TableCell sx={{ width: "20%" }}>Workflow</TableCell>
            <TableCell></TableCell>
          </TableRow>
        </TableHead>
        <TableBody>{device_liste}</TableBody>
      </Table>
    );
  }

  return null;
};

export default DeviceList;
