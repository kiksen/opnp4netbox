import Autocomplete from "@mui/material/Autocomplete";
import TextField from "@mui/material/TextField";
import { useEffect, useMemo } from "react";
import { useDispatch, useSelector } from "react-redux";

import { useGetSitesQuery } from "../../../store/slices/apiSlice.jsx";
import { setDeviceObj, setSiteObj } from "../../../store/slices/appSlice.jsx";
import ErrorMessage from "../../Message/ErrorMessage.jsx";
import { loadLastSiteId, saveLastSiteId } from "./lastSite.js";

const SiteSelect = () => {
  const { data, error, isError, isLoading } = useGetSitesQuery();
  const siteObj = useSelector((state) => state.app.selected_site_obj);
  const dispatch = useDispatch();

  // sorted copy - RTK Query results are frozen
  const sites = useMemo(
    () => [...(data ?? [])].sort((a, b) => a.name.localeCompare(b.name)),
    [data],
  );

  // restore the last chosen site once the sites are loaded
  useEffect(() => {
    if (siteObj || !data) return;
    const lastId = loadLastSiteId();
    const found = data.find((site) => String(site.id) === lastId);
    if (found) dispatch(setSiteObj(found));
  }, [data, siteObj, dispatch]);

  const handleChange = (_event, site) => {
    dispatch(setSiteObj(site));
    // otherwise the workplace keeps showing the device of the previous site
    dispatch(setDeviceObj(null));
    saveLastSiteId(site.id);
  };

  if (isError) return <ErrorMessage error={error} />;
  if (data?.length === 0) return <div>No sites found!</div>;

  return (
    <Autocomplete
      size="small"
      sx={{ width: { xs: "100%", sm: 280 } }}
      // list may grow with long site names, the field itself stays narrow
      slotProps={{
        popper: {
          placement: "bottom-start",
          style: { width: "max-content", minWidth: 280, maxWidth: 480 },
        },
      }}
      disableClearable
      // blur closes the popup right away - without it a second click was needed
      blurOnSelect
      loading={isLoading}
      options={sites}
      value={siteObj ?? null}
      onChange={handleChange}
      getOptionLabel={(site) => site.name}
      isOptionEqualToValue={(a, b) => a.id === b.id}
      renderInput={(params) => <TextField {...params} label="Site" />}
    />
  );
};

export default SiteSelect;
