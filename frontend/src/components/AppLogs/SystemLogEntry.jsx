import Chip from "@mui/material/Chip";

import TableCell from "@mui/material/TableCell";
import TableRow from "@mui/material/TableRow";
import Tooltip from "@mui/material/Tooltip";

import PersonIcon from "@mui/icons-material/Person";
import MicrosoftEntraIDIcon from "../../assets/MicrosoftEntraID.svg";

import { useState } from "react";
import { Typography } from "@mui/material";
import { setUserObj } from "../../store/slices/appSlice";
import { useSelector, useDispatch } from "react-redux";

const SystemLogEntry = ({ log_entry }) => {
  /* Shows one device table entry */

  const dispatch = useDispatch();
  //const userObj = useSelector((state) => state.app.selected_user_obj);

  const last_seen = new Date(log_entry.timestamp.slice(0, 23)); // Entfernt die überschüssigen Mikrosekunden

  const datePart = last_seen.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
  });
  const timePart = last_seen.toLocaleTimeString("de-DE", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  //console.log(device);

  const handleClickTableLine = () => {
    /* Sets the global clicked userObj */
    //dispatch(setUserObj(user_obj));
    //console.log(user);
  };

  //console.log(user);
  return (
    <>
      <TableRow
      // selected={user.id === userObj?.id}
      // hover
      // onClick={() => handleClickTableLine(user)}
      >
        <TableCell className="devices_column">
          {datePart} {timePart}
        </TableCell>
        <TableCell className="devices_column">
          {log_entry.preferred_username}
        </TableCell>
        <TableCell>{log_entry.message}</TableCell>
      </TableRow>
    </>
  );
};

export default SystemLogEntry;
