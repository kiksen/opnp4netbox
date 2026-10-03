import CachedIcon from "@mui/icons-material/Cached";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Typography from "@mui/material/Typography";

import { useUpdateDeviceFixMutation } from "../../store/slices/apiSlice.jsx";

function FindButton() {
  const [fixDevices, fixDevicesResult] = useUpdateDeviceFixMutation();

  const fixDevice_message = fixDevicesResult.isSuccess
    ? `${fixDevicesResult.data?.detail?.message}`
    : fixDevicesResult.isError
      ? `${fixDevicesResult.error?.data?.detail} / ${fixDevicesResult.error?.status}`
      : "";

  console.log(fixDevice_message);

  return (
    <Box
      variant="outlined"
      sx={(theme) => ({
        flex: { xs: "1 1 auto", md: "2.5 1 0" },
        border: "1px solid",
        borderColor: theme.palette.divider,
        borderRadius: 2,
        m: 2,
        p: 2,
      })}
    >
      <Typography variant="h6">
        Find lost devices and assign them to the default site.
      </Typography>
      <Button onClick={() => fixDevices()} startIcon={<CachedIcon />}>
        Start finding...
      </Button>
      <Typography>{fixDevice_message}</Typography>
    </Box>
  );
}

export default FindButton;
