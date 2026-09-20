import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
import ListItemText from "@mui/material/ListItemText";
import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import { setConfigDirty, setConfigObj } from "../../../store/slices/appSlice";
import ConfirmDiscardDialog from "./ConfirmDiscardDialog";

const ShowConfig = ({ config }) => {
  const dispatch = useDispatch();

  const configObj = useSelector((state) => state.app.selected_config_obj);
  const isDirty = useSelector((state) => state.app.config_is_dirty);

  const [showDiscardDialog, setShowDiscardDialog] = useState(false);

  const isSelected = config.id === configObj?.id;

  const handleClick = () => {
    if (isSelected) return;

    // the editor on the right has unsaved changes -> ask before switching
    if (isDirty) {
      setShowDiscardDialog(true);
      return;
    }

    dispatch(setConfigObj(config));
  };

  const handleDiscard = () => {
    setShowDiscardDialog(false);
    dispatch(setConfigDirty(false));
    dispatch(setConfigObj(config));
  };

  return (
    <>
      <ListItem disablePadding>
        <ListItemButton selected={isSelected} onClick={handleClick}>
          <ListItemText primary={config.name} secondary={config.description} />
        </ListItemButton>
      </ListItem>

      <ConfirmDiscardDialog
        open={showDiscardDialog}
        onCancel={() => setShowDiscardDialog(false)}
        onDiscard={handleDiscard}
      />
    </>
  );
};

export default ShowConfig;
