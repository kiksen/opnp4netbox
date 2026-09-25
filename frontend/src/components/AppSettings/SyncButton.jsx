import CachedIcon from "@mui/icons-material/Cached";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Typography from "@mui/material/Typography";
import { useEffect, useState } from "react";

import { useUpdateSiteSyncMutation } from "../../store/slices/apiSlice.jsx";

function SyncButton() {
  const [sync_message, setMessage] = useState("");
  const [syncSites, syncSiteResult] = useUpdateSiteSyncMutation();

  useEffect(() => {
    if (syncSiteResult.isSuccess) {
      setMessage(
        `Synchronized ${syncSiteResult.data.length} sites with Netbox`,
      );
    }

    if (syncSiteResult.isError) {
      console.log(syncSiteResult);
      setMessage(
        `Error: ${syncSiteResult?.error?.data?.detail?.message} / ${syncSiteResult.error.status}`,
      );
    }

    syncSiteResult.reset();
  }, [syncSiteResult.isError, syncSiteResult.isSuccess]);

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
        Synchronizes all locations with NetBox.
      </Typography>
      <Button onClick={() => syncSites()} startIcon={<CachedIcon />}>
        Start sync
      </Button>
      <Typography>{sync_message}</Typography>
    </Box>
  );
}

export default SyncButton;
