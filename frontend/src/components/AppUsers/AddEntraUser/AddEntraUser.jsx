import PersonAddIcon from "@mui/icons-material/PersonAdd";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import FormControl from "@mui/material/FormControl";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import Select from "@mui/material/Select";
import Snackbar from "@mui/material/Snackbar";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useState } from "react";

import {
  useCreateEntraUserMutation,
  useGetEntraGroupsQuery,
  useGetEntraUsersQuery,
} from "../../../store/slices/apiSlice";
import ErrorMessage from "../../Message/ErrorMessage.jsx";
import InfoMessage from "../../Message/InfoMessage.jsx";
import EntraUserTable from "./EntraUserTable.jsx";

const ALL_GROUPS = "";

const matchesSearch = (user, search) => {
  const text = `${user.name} ${user.preferred_username}`.toLowerCase();
  return text.includes(search.toLowerCase());
};

const AddEntraUser = () => {
  const [group, setGroup] = useState(ALL_GROUPS);
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState([]);
  const [snackbar, setSnackbar] = useState(null);

  const { data: groups } = useGetEntraGroupsQuery();
  const {
    data: users,
    error,
    isError,
    isSuccess,
  } = useGetEntraUsersQuery(group);
  const [createEntraUser, { isLoading }] = useCreateEntraUserMutation();

  if (isError) {
    return <ErrorMessage error={error} />;
  }

  if (!isSuccess) {
    return null;
  }

  const visibleUsers = users.filter((user) => matchesSearch(user, search));

  const handleToggle = (oid) => {
    if (selected.includes(oid)) {
      setSelected(selected.filter((selectedOid) => selectedOid !== oid));
      return;
    }
    setSelected([...selected, oid]);
  };

  const handleAddSelected = async () => {
    let added = 0;
    const errors = [];

    for (const oid of selected) {
      try {
        await createEntraUser(oid).unwrap();
        added += 1;
      } catch (error) {
        errors.push(error?.data?.detail?.message ?? "Request failed");
      }
    }

    setSelected([]);

    if (errors.length === 0) {
      setSnackbar({ severity: "success", text: `${added} user(s) added` });
      return;
    }
    setSnackbar({
      severity: "error",
      text: `${added} added, ${errors.length} failed: ${errors[0]}`,
    });
  };

  return (
    <Box
      sx={{
        pt: 2,
        px: 1,
        display: "flex",
        flexDirection: "column",
        minHeight: 0,
      }}
    >
      <Box sx={{ display: "flex", gap: 2, mb: 2 }}>
        <FormControl sx={{ width: "25ch" }}>
          <InputLabel id="entra-group-label">Group</InputLabel>
          <Select
            labelId="entra-group-label"
            value={group}
            label="Group"
            onChange={(event) => setGroup(event.target.value)}
          >
            <MenuItem value={ALL_GROUPS}>All groups</MenuItem>
            {groups?.map((entraGroup) => (
              <MenuItem key={entraGroup.id} value={entraGroup.name}>
                {entraGroup.name}
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        <TextField
          label="Search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
      </Box>

      {visibleUsers.length === 0 ? (
        <InfoMessage message="No users found" severity="info" />
      ) : (
        <Box sx={{ overflow: "auto" }}>
          <EntraUserTable
            users={visibleUsers}
            selected={selected}
            onToggle={handleToggle}
          />
        </Box>
      )}

      <Box sx={{ mt: 2 }}>
        <Button
          variant="outlined"
          size="large"
          startIcon={<PersonAddIcon />}
          disabled={selected.length === 0 || isLoading}
          onClick={handleAddSelected}
        >
          Add selected ({selected.length})
        </Button>
        <Typography variant="body2" sx={{ mt: 1 }}>
          New users get the role NoPermission. Set the role in the Users tab.
        </Typography>
      </Box>

      <Snackbar
        open={snackbar !== null}
        anchorOrigin={{ horizontal: "center", vertical: "bottom" }}
        autoHideDuration={3000}
        onClose={() => setSnackbar(null)}
      >
        <Alert
          severity={snackbar?.severity}
          variant="filled"
          onClose={() => setSnackbar(null)}
          sx={{ width: "100%" }}
        >
          {snackbar?.text}
        </Alert>
      </Snackbar>
    </Box>
  );
};

export default AddEntraUser;
