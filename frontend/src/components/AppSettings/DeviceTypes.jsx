import CachedIcon from "@mui/icons-material/Cached";
import CheckIcon from "@mui/icons-material/Check";
import CloseIcon from "@mui/icons-material/Close";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";

import {
  useGetDeviceTypesQuery,
  useSyncDeviceTypesMutation,
} from "../../store/slices/apiSlice";
import ErrorMessage from "../Message/ErrorMessage.jsx";

function DeviceTypes() {
  const { data, error, isError, isLoading } = useGetDeviceTypesQuery();
  const [syncDeviceTypes, syncResult] = useSyncDeviceTypesMutation();

  if (isError) return <ErrorMessage error={error} />;
  if (isLoading) return <Typography>Loading...</Typography>;

  const sync_message = syncResult.isSuccess
    ? `Synchronized ${syncResult.data.length} device types with Netbox`
    : syncResult.isError
      ? `Error: ${syncResult.error?.data?.detail?.message} / ${syncResult.error?.status}`
      : "";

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
        <Button onClick={() => syncDeviceTypes()} startIcon={<CachedIcon />}>
          Sync with Netbox
        </Button>
        <Typography>{sync_message}</Typography>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Model Name</TableCell>
              <TableCell>Platform</TableCell>
              <TableCell>Firmware File</TableCell>
              <TableCell>Target Version</TableCell>
              <TableCell>Flash</TableCell>
              <TableCell>Netbox</TableCell>
              <TableCell>Synced</TableCell>
              <TableCell>Error</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {data?.map((dt) => (
              <TableRow key={dt.device_type}>
                <TableCell>{dt.device_type}</TableCell>
                <TableCell>{dt.platform}</TableCell>
                <TableCell>{dt.firmware_filename}</TableCell>
                <TableCell>{dt.firmware_version}</TableCell>
                <TableCell>{dt.flash}</TableCell>
                <TableCell>
                  {dt.in_netbox ? (
                    <Tooltip title="Found in netbox">
                      <CheckIcon color="success" />
                    </Tooltip>
                  ) : (
                    <Tooltip title="Not found in netbox - last known values are used">
                      <CloseIcon color="disabled" />
                    </Tooltip>
                  )}
                </TableCell>
                <TableCell>
                  {dt.synced_at
                    ? new Date(dt.synced_at).toLocaleString()
                    : "never"}
                </TableCell>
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
