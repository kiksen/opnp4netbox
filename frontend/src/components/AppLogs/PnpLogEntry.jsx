import TableCell from "@mui/material/TableCell";
import TableRow from "@mui/material/TableRow";

const PnpLogEntry = ({ log_entry }) => {
  const last_seen = new Date(log_entry.timestamp.slice(0, 23));

  const datePart = last_seen.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
  });
  const timePart = last_seen.toLocaleTimeString("de-DE", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  return (
    <TableRow>
      <TableCell className="devices_column">
        {datePart} {timePart}
      </TableCell>
      <TableCell>{log_entry.message}</TableCell>
    </TableRow>
  );
};

export default PnpLogEntry;
