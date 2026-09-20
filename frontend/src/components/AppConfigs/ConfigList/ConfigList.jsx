import AddIcon from "@mui/icons-material/Add";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Divider from "@mui/material/Divider";
import List from "@mui/material/List";
import Typography from "@mui/material/Typography";
import { useState } from "react";

import { useGetConfigsQuery } from "../../../store/slices/apiSlice";
import ErrorMessage from "../../Message/ErrorMessage";
import InfoMessage from "../../Message/InfoMessage";
import NewConfigDialog from "./NewConfigDialog";
import ShowConfig from "./ShowConfig";

const ConfigList = () => {
  const [openNewDialog, setOpenNewDialog] = useState(false);

  const { data, error, isError, isLoading } = useGetConfigsQuery();

  if (isError) {
    return <ErrorMessage error={error} />;
  }

  return (
    <>
      <Box sx={{ display: "flex", alignItems: "center", pb: 1 }}>
        <Typography variant="h6" sx={{ flex: 1 }}>
          Configs
        </Typography>
        <Button startIcon={<AddIcon />} onClick={() => setOpenNewDialog(true)}>
          New config
        </Button>
      </Box>

      <Divider />

      {isLoading ? (
        <Typography sx={{ pt: 2 }}>Loading...</Typography>
      ) : data?.length ? (
        <List dense>
          {data.map((config) => (
            <ShowConfig key={config.id} config={config} />
          ))}
        </List>
      ) : (
        <Box sx={{ pt: 2 }}>
          <InfoMessage message="No configs yet" severity="info" />
        </Box>
      )}

      <NewConfigDialog
        open={openNewDialog}
        onClose={() => setOpenNewDialog(false)}
      />
    </>
  );
};

export default ConfigList;
