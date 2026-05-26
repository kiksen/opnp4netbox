import Typography from "@mui/material/Typography";

import { useDispatch, useSelector } from "react-redux";

import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import { useColorScheme, useTheme } from "@mui/material/styles";
import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import { useEffect } from "react";
import { useGetUsersQuery } from "../../store/slices/apiSlice";
import ListUser from "./UserList/ListUser";
import EditUser from "./EditUser/EditUser";

function AppUsers() {
  const theme = useTheme();

  return (
    <>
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
    </>
  );
}

export default AppUsers;
