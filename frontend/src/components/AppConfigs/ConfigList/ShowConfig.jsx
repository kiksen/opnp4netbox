import StarIcon from "@mui/icons-material/Star";
import StarBorderIcon from "@mui/icons-material/StarBorder";
import IconButton from "@mui/material/IconButton";
import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
import ListItemText from "@mui/material/ListItemText";
import Tooltip from "@mui/material/Tooltip";
import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import { useUpdateConfigMutation } from "../../../store/slices/apiSlice";
import { setConfigDirty, setConfigObj } from "../../../store/slices/appSlice";
import ConfirmDiscardDialog from "./ConfirmDiscardDialog";

const ShowConfig = ({ config }) => {
  const dispatch = useDispatch();
  const [updateConfig] = useUpdateConfigMutation();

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

  const handleToggleDefault = (event) => {
    event.stopPropagation();
    updateConfig({
      id: config.id,
      name: config.name,
      description: config.description,
      content: config.content,
      is_default: !config.is_default,
    });
  };

  return (
    <>
      <ListItem
        disablePadding
        secondaryAction={
          <Tooltip
            title={
              config.is_default
                ? "Default for auto-provisioning - click to unset"
                : "Mark as default for auto-provisioning"
            }
          >
            <IconButton edge="end" size="small" onClick={handleToggleDefault}>
              {config.is_default ? (
                <StarIcon color="warning" fontSize="small" />
              ) : (
                <StarBorderIcon fontSize="small" />
              )}
            </IconButton>
          </Tooltip>
        }
      >
        <ListItemButton
          selected={isSelected}
          onClick={handleClick}
          sx={{ pr: 5 }}
        >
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
