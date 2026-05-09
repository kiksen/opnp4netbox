import * as React from "react";

import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";

import ErrorMessage from "../Message/ErrorMessage.jsx";

import { useEffect, useState } from "react";

import { useGetSystemLogsQuery } from "../../store/slices/apiSlice.jsx";
import { useSelector, useDispatch } from "react-redux";
import SystemLogEntry from "./SystemLogEntry.jsx";
const SystemLogList = () => {
  const [limit, setLimit] = useState(20);
  const { data, error, isError, isSuccess, isLoading } = useGetSystemLogsQuery(
    limit,
    {
      pollingInterval: 5000,
      skipPollingIfUnfocused: true,
      refetchOnFocus: true,
      refetchOnReconnect: true,
    },
  );

  if (isError) {
    return <ErrorMessage error={error} />;
  }

  if (data && isSuccess && data.length === 0)
    return (
      <>
        <p>No system logs found</p>
      </>
    );

  if (isLoading) return <p>Loading...</p>;

  return (
    <>
      <Table aria-labelledby="tableTitle" stickyHeader>
        <TableHead>
          <TableRow>
            <TableCell>Datetime</TableCell>
            <TableCell>Preferred username</TableCell>
            <TableCell>Message</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {data.map((item) => (
            <SystemLogEntry key={item.id} log_entry={item} />
          ))}
        </TableBody>
      </Table>
    </>
  );
};

export default SystemLogList;
