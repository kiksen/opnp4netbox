import Box from "@mui/material/Box";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";

import { useGetInfoConfigQuery } from "../../store/slices/apiSlice";

function FullConfig() {
  const { data, isSuccess } = useGetInfoConfigQuery();

  return (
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
    </Box>
  );
}

export default FullConfig;
