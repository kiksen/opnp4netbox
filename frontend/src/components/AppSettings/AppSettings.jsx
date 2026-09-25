import Box from "@mui/material/Box";

import { useGetInfoConfigQuery } from "../../store/slices/apiSlice";
import ErrorMessage from "../Message/ErrorMessage.jsx";
import DeviceTypes from "./DeviceTypes.jsx";
import FindButton from "./FindButton.jsx";
import FullConfig from "./FullConfig.jsx";
import SyncButton from "./SyncButton.jsx";

function AppSettings() {
  const { error, isError } = useGetInfoConfigQuery();

  if (isError) {
    return <ErrorMessage error={error} />;
  }

  return (
    <Box sx={{ flexDirection: "column", overflow: "auto" }}>
      <SyncButton />

      <FindButton />

      <FullConfig />

      <DeviceTypes />
    </Box>
  );
}

export default AppSettings;
