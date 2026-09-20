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
import Outputview from "./Outputview";
// import { decrement, increment, incrementByAmount } from './store/slices/appSlice.jsx'
//import { setSiteObj } from './../../store/slices/appSlice.jsx'

function CustomTabPanel(props) {
  const { children, value, index, fill, ...other } = props;

  // Styles nur auf dem aktiven Panel setzen - sonst würde display: "flex"
  // das display: none des hidden-Attributs der inaktiven Panels überschreiben.
  // fill: der Tab streckt sich über die volle Spaltenhöhe (Scrollen im Inhalt),
  // sonst behält er seine Inhaltshöhe und scrollt im Panel.
  const panelSx =
    value !== index
      ? undefined
      : fill
      ? {
          flex: 1,
          minHeight: 0,
          display: "flex",
          flexDirection: "column",
          overflow: "hidden",
        }
      : { flex: 1, minHeight: 0, overflow: "auto" };

  return (
    <Box
      component="div"
      role="tabpanel"
      hidden={value !== index}
      id={`simple-tabpanel-${index}`}
      aria-labelledby={`simple-tab-${index}`}
      sx={panelSx}
      {...other}
    >
      {value === index && <>{children}</>}
    </Box>
  );
}

CustomTabPanel.propTypes = {
  children: PropTypes.node,
  index: PropTypes.number.isRequired,
  value: PropTypes.number.isRequired,
  fill: PropTypes.bool,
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
    <Box
      sx={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}
    >
      <Tabs
        value={tab}
        onChange={(event, newValue) => setTab(newValue)}
        aria-label="basic tabs example"
        sx={{ flexShrink: 0 }}
      >
        <Tab label="Logs" {...a11yProps(0)} />
        <Tab label="Topology" {...a11yProps(1)} />
        <Tab label="Infos" {...a11yProps(2)} />
        <Tab label="Output" {...a11yProps(3)} />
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

      <CustomTabPanel value={tab} index={3} fill>
        <Outputview />
      </CustomTabPanel>
    </Box>
  );
};

export default Workplace;
