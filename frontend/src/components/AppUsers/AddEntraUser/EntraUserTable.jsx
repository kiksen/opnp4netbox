import Checkbox from "@mui/material/Checkbox";
import Chip from "@mui/material/Chip";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";

const EntraUserRow = ({ user, isSelected, onToggle }) => {
  return (
    <TableRow hover>
      <TableCell padding="checkbox">
        <Checkbox
          checked={isSelected}
          disabled={user.already_added}
          onChange={() => onToggle(user.oid)}
          inputProps={{ "aria-label": `Select ${user.name}` }}
        />
      </TableCell>
      <TableCell>{user.name}</TableCell>
      <TableCell>{user.preferred_username}</TableCell>
      <TableCell>{user.groups.join(", ")}</TableCell>
      <TableCell>
        {user.already_added && <Chip label="Added" size="small" />}
      </TableCell>
    </TableRow>
  );
};

const EntraUserTable = ({ users, selected, onToggle }) => {
  return (
    <Table stickyHeader sx={{ tableLayout: "fixed", width: "100%" }}>
      <TableHead>
        <TableRow>
          <TableCell sx={{ width: "8%" }} />
          <TableCell sx={{ width: "25%" }}>Name</TableCell>
          <TableCell sx={{ width: "32%" }}>Preferred username</TableCell>
          <TableCell sx={{ width: "25%" }}>Groups</TableCell>
          <TableCell sx={{ width: "10%" }} />
        </TableRow>
      </TableHead>
      <TableBody>
        {users.map((user) => (
          <EntraUserRow
            key={user.oid}
            user={user}
            isSelected={selected.includes(user.oid)}
            onToggle={onToggle}
          />
        ))}
      </TableBody>
    </Table>
  );
};

export default EntraUserTable;
