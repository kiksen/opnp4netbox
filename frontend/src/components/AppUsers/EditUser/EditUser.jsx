import { useEffect, useState, useRef } from "react";
import { useSelector, useDispatch } from "react-redux";
import Box from "@mui/material/Box";
import { useMsal } from "@azure/msal-react";

import ErrorMessage from "../../Message/ErrorMessage.jsx";
import {
  useGetUserQuery,
  useUpdateUserRoleMutation,
  useGetSitesQuery,
  useDeleteUserSiteMutation,
  useUpdateUserSiteMutation,
  useDeleteUserMutation,
} from "../../../store/slices/apiSlice.jsx";
import { setUserObj } from "../../../store/slices/appSlice.jsx";

import EditUserRole from "./EditUserRole.jsx";

const EditUser = () => {
  /* Shows one device table entry */
  const dispatch = useDispatch();
  const roles = useSelector((state) => state.app.roles);
  const userObj = useSelector((state) => state.app.selected_user_obj);

  const { accounts } = useMsal();

  return (
    <>
      <EditUserRole />
    </>
  );
};

export default EditUser;
