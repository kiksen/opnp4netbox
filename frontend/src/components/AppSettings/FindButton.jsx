import CachedIcon from "@mui/icons-material/Cached";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Typography from "@mui/material/Typography";
import { useEffect, useState } from "react";

import { useUpdateDeviceFixMutation } from "../../store/slices/apiSlice.jsx";

function FindButton() {
  const [fixDevice_message, setFixDeviceMessage] = useState("");
  const [fixDevices, fixDevicesResult] = useUpdateDeviceFixMutation();

  useEffect(() => {
    if (fixDevicesResult.isSuccess) {
      setFixDeviceMessage(`${fixDevicesResult?.data?.detail?.message}`);
    }

    if (fixDevicesResult.isError) {
      setFixDeviceMessage(
        `${fixDevicesResult?.error?.data?.detail} / ${fixDevicesResult.error.status}`,
      );
    }
  }, [fixDevicesResult.isError, fixDevicesResult.isSuccess]);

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
