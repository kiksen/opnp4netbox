import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import { useTheme } from "@mui/material/styles";
import Typography from "@mui/material/Typography";
import { useSelector } from "react-redux";

import VersionStatus from "../Devices/VersionStatus.jsx";
import ProfileInfoBox from "./ProfileInfoBox";
import StackInfoBox from "./StackInfoBox";
import TlsBox from "./TlsBox";

// import { decrement, increment, incrementByAmount } from './store/slices/appSlice.jsx'
//import { setSiteObj } from './../../store/slices/appSlice.jsx'

const Infosview = () => {
  const theme = useTheme();

  //const [hover, setHover] = useState(false);
  const deviceObj = useSelector((state) => state.app.selected_device_obj);

  console.log(deviceObj);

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
          <VersionStatus device={deviceObj} />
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

        {deviceObj.deviceinfo && (
          <>
            <TlsBox deviceinfo={deviceObj.deviceinfo} />
            <ProfileInfoBox deviceinfo={deviceObj.deviceinfo} />
            <StackInfoBox deviceinfo={deviceObj.deviceinfo} />
          </>
        )}
      </Box>
    </>
  );
};

export default Infosview;
