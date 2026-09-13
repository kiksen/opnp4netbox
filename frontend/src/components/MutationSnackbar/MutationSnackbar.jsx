import { useEffect, useState, useRef } from "react";
import Typography from "@mui/material/Typography";
import DeleteForeverIcon from "@mui/icons-material/DeleteForever";
import { useSelector, useDispatch } from "react-redux";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import FormControl from "@mui/material/FormControl";
import Select from "@mui/material/Select";
import Box from "@mui/material/Box";
import DialogTitle from "@mui/material/DialogTitle";
import DialogContent from "@mui/material/DialogContent";
import DialogActions from "@mui/material/DialogActions";
import Dialog from "@mui/material/Dialog";

import Snackbar from "@mui/material/Snackbar";

import ErrorMessage from "../Message/ErrorMessage";
import {
  useGetUserQuery,
  useUpdateUserRoleMutation,
  useGetSitesQuery,
  useDeleteUserSiteMutation,
  useUpdateUserSiteMutation,
  useDeleteUserMutation,
} from "../../store/slices/apiSlice";
import { setUserObj } from "../../store/slices/appSlice";

import Alert from "@mui/material/Alert";
import InfoMessage from "../Message/InfoMessage.jsx";

import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
import ListItemIcon from "@mui/material/ListItemIcon";
import ListItemText from "@mui/material/ListItemText";
import Checkbox from "@mui/material/Checkbox";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";

const MutationSnackbar = ({
  open,
  mutation_result,
  success_message,
  error_message,
  severity,
  onClose,
}) => {
  /* muss einen gültigen Wert haben, welcher ist egal damit es kein Problem beim rendern von Select gibt,
  ursprünglich war hier userObj.role.role, aber das ist zu dem Zeitpunkt nicht sicher geladen */
  //console.log(error_message);
  return (
    <Snackbar
      open={open}
      anchorOrigin={{ horizontal: "center", vertical: "bottom" }}
      autoHideDuration={3000}
      onClose={onClose}
      //message="Note archived"
      //action={action}
    >
      <Alert
        onClose={onClose}
        //severity={mutation_result.isError ? "error" : "success"}
        severity={severity}
        variant="filled"
        sx={{ width: "100%" }}
      >
        {mutation_result?.isError
          ? error_message
          : mutation_result?.isSuccess
          ? `${success_message}`
          : "unknown error"}
        {/* {isError ? "Fehler beim Speichern" : "Erfolgreich gespeichert"} */}
      </Alert>
    </Snackbar>
  );
};

export default MutationSnackbar;
