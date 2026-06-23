import * as React from "react";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import ErrorMessage from "../Message/ErrorMessage.jsx";
import { useState } from "react";
import { useGetPnpLogsQuery } from "../../store/slices/apiSlice.jsx";
import PnpLogEntry from "./PnpLogEntry.jsx";

const PnpLogList = () => {
  const [limit, setLimit] = useState(20);
  const { data, error, isError, isSuccess, isLoading } = useGetPnpLogsQuery(
    limit,
    {
      pollingInterval: 5000,
      skipPollingIfUnfocused: true,
      refetchOnFocus: true,
      refetchOnReconnect: true,
    },
  );

  if (isError) return <ErrorMessage error={error} />;
  if (data && isSuccess && data.length === 0) return <p>No pnp logs found</p>;
  if (isLoading) return <p>Loading...</p>;

  return (
    <Table aria-labelledby="tableTitle" stickyHeader>
      <TableHead>
        <TableRow>
          <TableCell>Datetime</TableCell>
          <TableCell>Message</TableCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {data.map((item) => (
          <PnpLogEntry key={item.id} log_entry={item} />
        ))}
      </TableBody>
    </Table>
  );
};

export default PnpLogList;
