import * as React from "react";

import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";

import ErrorMessage from "../../Message/ErrorMessage.jsx";
import ShowUser from "./ShowUser.jsx";

import { useEffect, useState } from "react";

import {
  useGetUsersQuery,
  useGetUserRolesQuery,
} from "../../../store/slices/apiSlice.jsx";
import { setRoles, setUserObj } from "../../../store/slices/appSlice.jsx";
import { useSelector, useDispatch } from "react-redux";

const ListUser = () => {
  const dispatch = useDispatch();
  const userObj = useSelector((state) => state.app.userObj);
  const { data, error, isError, isSuccess } = useGetUsersQuery();
  const {
    data: rolesData,
    isSuccess: rolesIsSuccess,
    isLoading: rolesIsLoading,
    isError: rolesIsError,
    error: rolesError,
  } = useGetUserRolesQuery();

  useEffect(() => {
    dispatch(setRoles(rolesData));
  }, [rolesData]);

  // useEffect(() => {
  //   dispatch(setUserObj(userObj));
  // }, [data]);

  if (isError) {
    return <ErrorMessage error={error} />;
  }
  if (rolesIsError) {
    return <ErrorMessage error={rolesError} />;
  }

  if (data && isSuccess && data.length === 0)
    return (
      <>
        <p>No users found</p>
      </>
    );

  if (data && isSuccess && data.length === 0)
    return (
      <>
        <p>No users found</p>
      </>
    );

  if (rolesData && rolesIsSuccess && rolesData.length === 0)
    return (
      <>
        <p>No roles found</p>
      </>
    );

  if (data && isSuccess && rolesIsSuccess && data.length > 0) {
    const user_list = data.map((user) => (
      <ShowUser key={user.id} user={user} roles={rolesData} />
    ));

    return (
      <Table
        aria-labelledby="tableTitle"
        stickyHeader
        sx={{ tableLayout: "fixed", width: "100%" }}
      >
        <TableHead>
          <TableRow>
            <TableCell sx={{ width: "50%" }}>Preferred username</TableCell>
            <TableCell sx={{ width: "10%" }}>Type</TableCell>
            <TableCell sx={{ width: "15%" }}>Role</TableCell>
            <TableCell sx={{ width: "20%" }}>last seen</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>{user_list}</TableBody>
      </Table>
    );
  }

  return null;
};

export default ListUser;
