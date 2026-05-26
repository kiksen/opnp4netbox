import Chip from "@mui/material/Chip";

import TableCell from "@mui/material/TableCell";
import TableRow from "@mui/material/TableRow";
import Tooltip from "@mui/material/Tooltip";

import PersonIcon from "@mui/icons-material/Person";
import MicrosoftEntraIDIcon from "../../../assets/MicrosoftEntraID.svg";

import { useState } from "react";
import { Typography } from "@mui/material";
import { setUserObj } from "../../../store/slices/appSlice";
import { useSelector, useDispatch } from "react-redux";
import { useEffect } from "react";
const ShowUser = ({ user }) => {
  /* Shows one device table entry */

  const dispatch = useDispatch();
  const userObj = useSelector((state) => state.app.selected_user_obj);

  const last_seen = new Date(user.last_seen.slice(0, 23)); // Entfernt die überschüssigen Mikrosekunden

  const datePart = last_seen.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
  });
  const timePart = last_seen.toLocaleTimeString("de-DE", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  const handleClickTableLine = (user_obj) => {
    /* Sets the global clicked userObj */
    dispatch(setUserObj(user_obj));
    //console.log(user);
  };

  //console.log(user);
  return (
    <>
      <TableRow
        selected={user.id === userObj?.id}
        hover
        onClick={() => handleClickTableLine(user)}
      >
        <TableCell className="devices_column">
          <Typography>{user.preferred_username}</Typography>
          <Typography variant="caption">{user.name}</Typography>
        </TableCell>
        <TableCell className="devices_column">
          {user.user_type == "local" ? (
            <Tooltip title="local user" placement="top-start">
              <PersonIcon />
            </Tooltip>
          ) : (
            <Tooltip title="Entra ID user" placement="top-start">
              <img
                src={MicrosoftEntraIDIcon}
                alt="Microsoft Entra ID"
                style={{ width: 24, height: 24 }}
              />
            </Tooltip>
          )}
        </TableCell>
        <TableCell>{user.role.role}</TableCell>

        <TableCell className="devices_column">
          {datePart} {timePart}
        </TableCell>
      </TableRow>
    </>
  );
};

export default ShowUser;
