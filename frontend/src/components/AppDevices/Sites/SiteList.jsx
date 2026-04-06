import List from "@mui/material/List";
import ShowSite from "./ShowSite.jsx";
import { useDispatch, useSelector } from "react-redux";
//import { setToken } from "../../../store/slices/appSlice.jsx";
import { useGetSitesQuery } from "../../../store/slices/apiSlice.jsx";
import { loginRequest } from "../../../msalConfig.js";
import { useMsal, useIsAuthenticated } from "@azure/msal-react";
import ErrorMessage from "../../Message/ErrorMessage.jsx";
// import { decrement, increment, incrementByAmount } from './store/slices/appSlice.jsx'

const SiteList = () => {
  // const token = useSelector((state) => state.app.token);
  const dispatch = useDispatch();
  const { data, error, isError, isSuccess, isFetching, isLoading } =
    useGetSitesQuery();

  //const { instance, accounts } = useMsal();
  // console.log(accounts, " ", instance);

  // if (accounts.length > 0) {
  //   //instance.getAccount();
  //   instance.setActiveAccount(accounts[0]);
  //   instance.acquireTokenSilent(loginRequest).then((responseToken) => {
  //     console.log("HIER Site LIst Token get ", responseToken);
  //     //dispatch(setToken(responseToken.idToken));
  //   });
  // }

  //useGetSitesQuery({ skip: !token });

  if (isError && error) {
    return <ErrorMessage error={error} />;
  }

  if (isSuccess && data && data.length == 0) {
    return <div>No sites found! May be you don't have any permissons!</div>;
  }

  if (error || isFetching || !isSuccess) return null;

  if (isSuccess) {
    const sites = data.map((site) => {
      return <ShowSite key={site.id} site={site} />;
    });

    //           "--ListItem-radius": "md",
    //           "--ListItem-minHeight": "18px",
    return (
      <List
        sx={{ disablePadding: false }}
        // sx={{
        //   "--ListItem-paddingY": "1px",
        //   "--ListItem-paddingX": "6px",
        // }}
      >
        {sites}
      </List>
    );
  }

  return null;
};

export default SiteList;
