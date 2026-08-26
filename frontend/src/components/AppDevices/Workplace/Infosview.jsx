import { useTheme } from "@mui/material/styles";
import { useSelector } from "react-redux";
import { useGetDeviceLogsQuery } from "../../../store/slices/apiSlice";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import CachedIcon from "@mui/icons-material/Cached";
import Typography from "@mui/material/Typography";
import TopologyElement from "./TopologyElement";
import Dialog from "@mui/material/Dialog";
import { useState } from "react";
import Tabs from "@mui/material/Tabs";
import Tab from "@mui/material/Tab";
// import { decrement, increment, incrementByAmount } from './store/slices/appSlice.jsx'
//import { setSiteObj } from './../../store/slices/appSlice.jsx'

const Infosview = () => {
  const theme = useTheme();

  //const [hover, setHover] = useState(false);
  const deviceObj = useSelector((state) => state.app.selected_device_obj);

  return (
    <>
      <Box
        variant="outlined"
        sx={{
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          mt: 2,
          p: 2,
        }}
      >
        <Typography variant="h6" sx={{ pt: 0 }}>
          Pnp Profile:
        </Typography>
        <Paper elevation={3} sx={{ p: 1 }}>
          {deviceObj.pnp_profile_name}
        </Paper>

        <Typography variant="h6" sx={{ pt: 2 }}>
          Exists in Netbox:
        </Typography>
        <Paper elevation={3} sx={{ p: 1 }}>
          {deviceObj.exists_in_netbox ? "Yes" : "No"}
        </Paper>

        <Typography variant="h6" sx={{ pt: 2 }}>
          Serial Number:
        </Typography>
        <Paper elevation={3} sx={{ p: 1 }}>
          {deviceObj.serial_number}
        </Paper>

        <Typography variant="h6" sx={{ pt: 2 }}>
          Model Type:
        </Typography>
        <Paper elevation={3} sx={{ p: 1 }}>
          {deviceObj.model_type}
        </Paper>

        <Typography variant="h6" sx={{ pt: 2 }}>
          Software Version:
        </Typography>
        <Paper elevation={3} sx={{ p: 1 }}>
          {deviceObj.software_version}
        </Paper>

        <Typography variant="h6" sx={{ pt: 2 }}>
          First seen:
        </Typography>
        <Paper elevation={3} sx={{ p: 1 }}>
          {deviceObj.first_seen}
        </Paper>
        <Typography variant="h6" sx={{ pt: 2 }}>
          Last seen:
        </Typography>
        <Paper elevation={3} sx={{ p: 1 }}>
          {deviceObj.last_seen}
        </Paper>
      </Box>
    </>
  );
};

export default Infosview;
