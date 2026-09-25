import Box from "@mui/material/Box";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";

import { useGetDeviceTypesQuery } from "../../store/slices/apiSlice";
import ErrorMessage from "../Message/ErrorMessage.jsx";

function DeviceTypes() {
  const { data, error, isError, isLoading } = useGetDeviceTypesQuery();

  if (isError) return <ErrorMessage error={error} />;
  if (isLoading) return <Typography>Loading...</Typography>;

  return (
    <>
      <Box
        sx={(theme) => ({
          overflow: "auto",
          flex: { xs: "1 1 auto", md: "2.5 1 0" },
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          m: 2,
          p: 2,
        })}
      >
        <Typography variant="h6">Device Types</Typography>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Model</TableCell>
              <TableCell>Platform</TableCell>
              <TableCell>Firmware File</TableCell>
              <TableCell>Flash</TableCell>
              <TableCell>Error</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {data?.map((dt) => (
              <TableRow key={dt.device_type}>
                <TableCell>{dt.device_type}</TableCell>
                <TableCell>{dt.platform}</TableCell>
                <TableCell>{dt.firmware_filename}</TableCell>
                <TableCell>{dt.flash}</TableCell>
                <TableCell sx={{ color: dt.error ? "error.main" : "inherit" }}>
                  {dt.error}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Box>
    </>
  );
}

export default DeviceTypes;
