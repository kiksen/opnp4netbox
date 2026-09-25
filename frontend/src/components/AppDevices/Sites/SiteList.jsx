import List from "@mui/material/List";

import { useGetSitesQuery } from "../../../store/slices/apiSlice.jsx";
import ErrorMessage from "../../Message/ErrorMessage.jsx";
import ShowSite from "./ShowSite.jsx";
// import { decrement, increment, incrementByAmount } from './store/slices/appSlice.jsx'

const SiteList = () => {
  const { data, error, isError, isSuccess, isFetching, isLoading } =
    useGetSitesQuery();

  if (isError) {
    return <ErrorMessage error={error} />;
  }

  if (isLoading) {
    return <div>Loading sites...</div>;
  }

  if (isSuccess && data && data.length == 0) {
    return <div>No sites found!</div>;
  }

  if (error || isFetching || !isSuccess) return null;

  if (isSuccess) {
    const sites = data.map((site) => {
      return <ShowSite key={site.id} site={site} />;
    });

    return <List sx={{ disablePadding: false }}>{sites}</List>;
  }

  return null;
};

export default SiteList;
