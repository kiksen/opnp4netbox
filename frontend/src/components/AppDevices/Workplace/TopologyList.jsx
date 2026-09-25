import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import Typography from "@mui/material/Typography";
import { useSelector } from "react-redux";

import TopologyElement from "./TopologyElement";

function TopologyList() {
  const theme = useTheme();

  const deviceObj = useSelector((state) => state.app.selected_device_obj);

  const topology = deviceObj?.topology ? deviceObj.topology : [];

  const groupedTopology = topology.reduce((acc, item) => {
    const key = item.local.interface;
    if (!acc[key]) acc[key] = { local: item.local, remotes: [] };
    acc[key].remotes.push(item.remote);
    return acc;
  }, {});

  return (
    <>
      <Box
        variant="outlined"
        sx={{
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          mt: 2,
          pt: 2,
          pl: 2,
          pb: 2,
        }}
      >
        <Typography variant="h6" sx={{ pt: 1, pb: 1 }}>
          Topology information (cdp/lldp):
        </Typography>
        {Object.values(groupedTopology).map((group, index) => (
          <TopologyElement key={index} element={group} />
        ))}
      </Box>
    </>
  );
}

export default TopologyList;
