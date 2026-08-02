import PropTypes from "prop-types";

import { useTheme } from "@mui/material/styles";
import { useSelector } from "react-redux";
import { useGetDeviceLogsQuery } from "../../../store/slices/apiSlice";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import CachedIcon from "@mui/icons-material/Cached";
import Typography from "@mui/material/Typography";
import ElapsedTime from "./ElapsedTime";
import Dialog from "@mui/material/Dialog";
import { useState } from "react";
import Tabs from "@mui/material/Tabs";
import Tab from "@mui/material/Tab";
import Logview from "./Logview";
import TopologyList from "./TopologyList";
import Infosview from "./Infosview";
// import { decrement, increment, incrementByAmount } from './store/slices/appSlice.jsx'
//import { setSiteObj } from './../../store/slices/appSlice.jsx'

function CustomTabPanel(props) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`simple-tabpanel-${index}`}
      aria-labelledby={`simple-tab-${index}`}
      {...other}
    >
      {value === index && <>{children}</>}
    </div>
  );
}

CustomTabPanel.propTypes = {
  children: PropTypes.node,
  index: PropTypes.number.isRequired,
  value: PropTypes.number.isRequired,
};

function a11yProps(index) {
  return {
    id: `simple-tab-${index}`,
    "aria-controls": `simple-tabpanel-${index}`,
  };
}

const Workplace = () => {
  const theme = useTheme();
  const [tab, setTab] = useState(0);

  //const [hover, setHover] = useState(false);
  const deviceObj = useSelector((state) => state.app.selected_device_obj);

  if (!deviceObj)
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
          <Typography>No device selected!</Typography>
        </Box>
      </>
    );

  return (
    <>
      <Tabs
        value={tab}
        onChange={(event, newValue) => setTab(newValue)}
        aria-label="basic tabs example"
      >
        <Tab label="Logs" {...a11yProps(0)} />
        <Tab label="Topology" {...a11yProps(1)} />
        <Tab label="Infos" {...a11yProps(2)} />
      </Tabs>

      <CustomTabPanel value={tab} index={0}>
        <Logview />
      </CustomTabPanel>

      <CustomTabPanel value={tab} index={1}>
        <TopologyList />
      </CustomTabPanel>

      <CustomTabPanel value={tab} index={2}>
        <Infosview />
      </CustomTabPanel>
    </>
  );
};

export default Workplace;
