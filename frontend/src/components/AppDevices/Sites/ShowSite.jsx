import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
//import ListItemContent from '@mui/material/ListItem'
import ListItemText from "@mui/material/ListItemText";

import { useDispatch, useSelector } from "react-redux";
// import { decrement, increment, incrementByAmount } from './store/slices/appSlice.jsx'
import { setSiteObj, setDeviceObj } from "./../../../store/slices/appSlice.jsx";

const ShowSite = ({ site }) => {
  const siteObj = useSelector((state) => state.app.selected_site_obj);
  const dispatch = useDispatch();

  const handleClick = (siteObj) => {
    // set clicked site
    dispatch(setSiteObj(siteObj));
    // reset selected device since we didn't click one yet, otherwise workplace will still display the last device which is wrong.
    dispatch(setDeviceObj(null));
  };

  // alt aus div vor JoyUI: className={`sites_row ${ hover ? 'sites_row_hover' :'' }${ site.id === siteObj?.id && !hover ? 'sites_row_clicked' : ''}`}
  // <div className="spalte_row spalte_row_clicked" onClick={() => handleClick(site) }>
  //  ${ site.id === siteObj.id ? '' : ''}

  return (
    <ListItem onClick={() => handleClick(site)}>
      <ListItemButton selected={site.id === siteObj?.id}>
        <ListItemText>{site.name.substring(0, 14)}</ListItemText>
      </ListItemButton>
    </ListItem>
  );
};

export default ShowSite;
