import { useTheme } from "@mui/material/styles";
import { useSelector } from "react-redux";
import { useGetDeviceLogsQuery } from "../../../store/slices/apiSlice";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import CachedIcon from "@mui/icons-material/Cached";
import Typography from "@mui/material/Typography";
import ElapsedTime from "./ElapsedTime";
import TopologyElement from "./TopologyElement";
import Dialog from "@mui/material/Dialog";
// import { decrement, increment, incrementByAmount } from './store/slices/appSlice.jsx'
//import { setSiteObj } from './../../store/slices/appSlice.jsx'

function dateMaker(datetime) {
  const date = new Date(datetime.slice(0, 23)); // Entfernt die überschüssigen Mikrosekunden

  const datePart = date.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
  });
  const timePart = date.toLocaleTimeString("de-DE", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  return `${datePart} ${timePart}`;
}

const Workplace = () => {
  const theme = useTheme();

  //const [hover, setHover] = useState(false);
  const deviceObj = useSelector((state) => state.app.selected_device_obj);

  const { isError, isLoading, isSuccess, data, refetch } =
    useGetDeviceLogsQuery(deviceObj?.id, {
      skip: !deviceObj,
      pollingInterval: 3500,
      skipPollingIfUnfocused: true,
      refetchOnFocus: true,
      refetchOnReconnect: true,
    });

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
          p: 2,
        }}
      >
        <Typography variant="h6" sx={{ pt: 0 }}>
          Last seen:
        </Typography>
        <Paper elevation={3} sx={{ p: 1 }}>
          <ElapsedTime timestamp={deviceObj.last_seen} sx={{ pl: 2 }} />
        </Paper>
      </Box>

      <Box
        variant="outlined"
        sx={{
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          mt: 2,
          pl: 2,
        }}
      >
        <Typography variant="h6" sx={{ pt: 2 }}>
          Device log:
        </Typography>
        <Box sx={{ pt: 1, pb: 2, display: "flex", justifyContent: "left" }}>
          <Button
            startIcon={<CachedIcon />}
            loading={isLoading}
            onClick={() => refetch()}
          >
            Refresh log
          </Button>
        </Box>

        <Paper elevation={3} sx={{ p: 2, mb: 2 }}>
          {isSuccess
            ? data.map((line, index) => (
                <Box
                  key={index}
                  sx={{ pb: 1, display: "flex", flexDirection: "column" }}
                >
                  <Typography
                    variant="body2"
                    sx={{ color: "primary.main", fontWeight: 300 }}
                  >
                    {dateMaker(line.timestamp)} ({line.preferred_username})
                  </Typography>
                  <Typography>{line.message}</Typography>
                </Box>
              ))
            : "No logs yet!"}
        </Paper>
      </Box>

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
};

export default Workplace;
