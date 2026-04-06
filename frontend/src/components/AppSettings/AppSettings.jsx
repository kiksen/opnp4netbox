import Typography from "@mui/material/Typography";

import { useDispatch, useSelector } from "react-redux";
import Paper from "@mui/material/Paper";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import { useEffect, useState } from "react";
import { useGetInfoConfigQuery } from "../../store/slices/apiSlice";
import ErrorMessage from "../Message/ErrorMessage.jsx";
import { useUpdateSiteSyncMutation } from "../../store/slices/apiSlice.jsx";
import CachedIcon from "@mui/icons-material/Cached";

function AppSettings() {
  const theme = useTheme();

  const { data, error, isError, isSuccess, refetch } = useGetInfoConfigQuery();

  const [sync_message, setMessage] = useState("");

  const [syncSites, syncSiteResult] = useUpdateSiteSyncMutation();

  useEffect(() => {
    if (syncSiteResult.isSuccess) {
      setMessage(
        `Synchronized ${syncSiteResult.data.length} sites with Netbox`,
      );
    }

    if (syncSiteResult.isError) {
      setMessage(
        `Error ${syncSiteResult?.error?.data?.detail} / ${syncSiteResult.error.status}`,
      );
    }

    syncSiteResult.reset();
  }, [syncSiteResult.isError, syncSiteResult.isSuccess]);

  if (isError) {
    return <ErrorMessage error={error} />;
  }

  const handleSyncSites = () => {
    syncSites();
  };

  console.log(syncSiteResult?.error?.data?.detail);
  console.log(sync_message);

  return (
    <>
      {/* Spalte 1  -> hatte mal               justifyContent: "flex-start" */}
      {/* <Box
        variant="outlined"
        sx={{
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          overflow: "auto",
          flex: {
            xs: "1 1 auto",
            md: "0.5 1 0",
          },
          m: 2,
          p: 2,
        }}
      >
        Settings Baby!
      </Box> */}

      <Box
        variant="outlined"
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
        <Typography variant="h6">Full configuraiton</Typography>
        <Paper elevation={3} sx={{ p: 2 }}>
          <Typography component="pre" sx={{ whiteSpace: "pre-wrap" }}>
            {isSuccess ? JSON.stringify(data, null, 4) : "no data found!"}
          </Typography>
        </Paper>

        <Typography sx={{ pt: 2 }}>
          Synchronizes all locations with NetBox.
        </Typography>
        <Button onClick={handleSyncSites} startIcon={<CachedIcon />}>
          Start sync
        </Button>
        <Typography>{sync_message}</Typography>
      </Box>
    </>
  );
}

export default AppSettings;
