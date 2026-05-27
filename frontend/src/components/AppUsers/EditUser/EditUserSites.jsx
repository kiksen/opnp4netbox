import { useEffect } from "react";
import { useSelector, useDispatch } from "react-redux";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
import ListItemText from "@mui/material/ListItemText";
import Checkbox from "@mui/material/Checkbox";

import ErrorMessage from "../../Message/ErrorMessage";
import {
  useGetUserQuery,
  useGetSitesQuery,
  useDeleteUserSiteMutation,
  useUpdateUserSiteMutation,
} from "../../../store/slices/apiSlice";
import { setUserObj } from "../../../store/slices/appSlice";
import InfoMessage from "../../Message/InfoMessage.jsx";

const EditUserRole = () => {
  const dispatch = useDispatch();
  const userObj = useSelector((state) => state.app.selected_user_obj);

  const [updateUserSite] = useUpdateUserSiteMutation();
  const [deleteUserSite] = useDeleteUserSiteMutation();

  const {
    isSuccess: isSuccessUser,
    isError: isErrorUser,
    error: errorUser,
    isLoading: isLoadingUser,
    data: user,
  } = useGetUserQuery(userObj?.id, { skip: !userObj });

  const {
    isError: isErrorSites,
    error: errorSites,
    isLoading: isLoadingSites,
    data: sites,
  } = useGetSitesQuery();

  useEffect(() => {
    if (user) {
      dispatch(setUserObj(user));
    }
  }, [user]);

  if (!userObj) {
    return <InfoMessage message="No user selected" severity="info" />;
  }

  if (isLoadingUser) {
    return <InfoMessage message="Users loading..." severity="info" />;
  }
  if (isErrorUser) return <ErrorMessage error={errorUser} />;

  if (isLoadingSites)
    return <InfoMessage message="Loading sites..." severity="info" />;

  if (isErrorSites) return <ErrorMessage error={errorSites} />;

  const selectedSites = userObj.sites.map((item) => item.slug);

  const handleSiteCheckBoxChange = (site_slug, isChecked) => {
    if (isChecked) {
      updateUserSite({ id: userObj.id, site_slug });
    } else {
      deleteUserSite({ id: userObj.id, site_slug });
    }
  };

  return (
    <List>
      {sites.map((site) => (
        <ListItem key={site.id}>
          <ListItemButton>
            <Checkbox
              edge="start"
              checked={selectedSites.includes(site.slug)}
              disableRipple
              onChange={(event) =>
                handleSiteCheckBoxChange(site.slug, event.target.checked)
              }
            />
            <ListItemText>{site.display}</ListItemText>
          </ListItemButton>
        </ListItem>
      ))}
    </List>
  );
};

export default EditUserRole;
