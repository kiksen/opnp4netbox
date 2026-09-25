import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";

import ConfigList from "./ConfigList/ConfigList";
import ConfigEditor from "./Editor/ConfigEditor";

/*
  Master-detail layout: the config list on the left, the editor on the right.
  Both boxes are rendered directly into the flex row of MainLayout (App.jsx),
  same idea as AppDevices.jsx.
*/
function AppConfigs() {
  const theme = useTheme();

  return (
    <>
      <Box
        variant="outlined"
        sx={{
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          overflow: "auto",
          flex: { xs: "1 1 auto", md: "1 1 0" },
          m: 2,
          p: 2,
        }}
      >
        <ConfigList />
      </Box>

      <Box
        variant="outlined"
        sx={{
          border: "1px solid",
          borderColor: theme.palette.divider,
          borderRadius: 2,
          // the editor has to take the remaining height and scroll internally,
          // so this column must not scroll itself
          display: "flex",
          flexDirection: "column",
          minHeight: 0,
          overflow: "hidden",
          flex: { xs: "1 1 auto", md: "3 1 0" },
          m: 2,
          p: 2,
        }}
      >
        <ConfigEditor />
      </Box>
    </>
  );
}

export default AppConfigs;
