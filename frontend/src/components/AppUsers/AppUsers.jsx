import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import Tab from "@mui/material/Tab";
import Tabs from "@mui/material/Tabs";
import { useState } from "react";

import AddEntraUser from "./AddEntraUser/AddEntraUser";
import AddLocalUser from "./AddLocalUser/AddLocalUser";
import EditUser from "./EditUser/EditUser";
import ListUser from "./UserList/ListUser";

function AppUsers() {
  const theme = useTheme();
  const [tab, setTab] = useState(0);

  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "column",
        flex: 1,
        minHeight: 0,
        width: "100%",
      }}
    >
      <Tabs value={tab} onChange={(event, newValue) => setTab(newValue)}>
        <Tab label="Users" />
        <Tab label="Add Local User" />
        <Tab label="Add Entra User" />
      </Tabs>

      {tab === 0 && (
        <Box
          sx={{
            minHeight: 0,
            display: "flex",
            flex: 1,
            flexDirection: { xs: "column", md: "row" },
          }}
        >
          {/* Spalte 1  -> hatte mal               justifyContent: "flex-start" */}
          <Box
            variant="outlined"
            sx={{
              border: "1px solid",
              borderColor: theme.palette.divider,
              borderRadius: 2,
              overflow: "auto",
              flex: {
                xs: "1 1 auto",
                md: "2 1 0",
              },
              m: 2,
              p: 2,
            }}
          >
            <ListUser />
          </Box>

          <Box
            variant="outlined"
            sx={(theme) => ({
              overflow: "auto",
              flex: { xs: "1 1 auto", md: "1 1 0" },
              flexDirection: "column",
              border: "1px solid",
              borderColor: theme.palette.divider,
              borderRadius: 2,
              m: 2,
              p: 2,
            })}
          >
            <EditUser />
          </Box>

          {/* Ende Hauptbereich der drei Spalten */}
        </Box>
      )}

      {tab !== 0 && (
        <Box
          sx={{
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 2,
            overflow: "auto",
            m: 2,
            p: 2,
          }}
        >
          {tab === 1 && <AddLocalUser />}
          {tab === 2 && <AddEntraUser />}
        </Box>
      )}
    </Box>
  );
}

export default AppUsers;
