import MoreVertIcon from "@mui/icons-material/MoreVert";
import IconButton from "@mui/material/IconButton";
import Menu from "@mui/material/Menu";
import MenuItem from "@mui/material/MenuItem";
import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import {
  DEFAULT_CONFIG,
  DELETE,
  DEVICEINFO,
  EXEC,
  GET_RUNNING,
  IMAGE,
  NETBOX_CONFIG,
  RELOAD,
  TOPOLOGY,
  WORKS_LIST,
  WRITE_ERASE,
  WRITE_MEM,
} from "../../../constants.js";
import {
  useDeleteDeviceMutation,
  useSetDeviceWorkMutation,
} from "../../../store/slices/apiSlice.jsx";
import { setDeviceObj } from "../../../store/slices/appSlice.jsx";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar.jsx";
import DefaultConfigDialog from "./dialog_config.jsx";
import ImageUpgradeDialog from "./dialog_image.jsx";
import OtherDialog from "./dialog_other.jsx";

const options = [
  {
    label: "Upgrade firmware",
    value: IMAGE,
    needs_netbox: true,
    divider: true,
  },
  // { label: "---1", value: "---1", needs_netbox: false },
  {
    label: "Send netbox config",
    value: NETBOX_CONFIG,
    needs_netbox: true,
    divider: false,
  },
  {
    label: "Send config",
    value: DEFAULT_CONFIG,
    needs_netbox: false,
    divider: true,
  },
  {
    label: "Write memory",
    value: WRITE_MEM,
    needs_netbox: true,
    divider: false,
  },
  {
    label: "Write erase",
    value: WRITE_ERASE,
    needs_netbox: true,
    divider: false,
  },
  {
    label: "Get running config",
    value: GET_RUNNING,
    needs_netbox: true,
    divider: true,
  },
  // { label: "---2", value: "---2", needs_netbox: false },
  {
    label: "Get device information!",
    value: DEVICEINFO,
    needs_netbox: false,
    divider: false,
  },
  {
    label: "Get topology information!",
    value: TOPOLOGY,
    needs_netbox: false,
    divider: true,
  },
  // { label: "---3", value: "---3", needs_netbox: false },
  { label: "Reload device", value: RELOAD, needs_netbox: false, divider: true },
  // { label: "---4", value: "---4", needs_netbox: false },
  {
    label: "Delete device from DB",
    value: DELETE,
    needs_netbox: false,
    divider: false,
  },
];

const ITEM_HEIGHT = 48;

export function LongMenu() {
  // anchorEl wird gesetzt wenn man irgendwo klickt also "not null"
  const [anchorEl, setAnchorEl] = useState(null);
  // dann wird das Menü geöffnet
  const open = Boolean(anchorEl);

  const dispatch = useDispatch();
  const deviceObj = useSelector((state) => state.app.selected_device_obj);
  const siteObj = useSelector((state) => state.app.selected_site_obj);
  const logged_on_user = useSelector((state) => state.app.logged_on_user);

  const [setDeviceWork, result_setDeviceWork] = useSetDeviceWorkMutation();
  const [snackBarWorkOpen, setSnackbarWorkOpen] = useState(false);

  const [deleteDevice, result_DeleteDevice] = useDeleteDeviceMutation();

  const [clicked_option, setClickedOption] = useState(null);

  // öffnen des Send Default Config Dialoges
  const [open_config_dialog, setOpenConfigDialog] = useState(false);
  const [open_other_dialog, setOpenOtherDialog] = useState(false);
  const [open_image_dialog, setOpenImageDialog] = useState(false);

  useEffect(() => {
    //console.log("RENDER deviceObj:", deviceObj);
  }, [deviceObj]);

  const handleCloseSnackbar = () => {
    // Snackbar was closed, set handle to false
    setSnackbarWorkOpen(false);
  };

  const handleYes = (option, parameters = {}) => {
    /* Is executed if the user clicks Yes in the model window.
       Is used to update work of a device
     */

    //console.log("Option ", option);

    /* if clicked option is a pnp work (see constants.py) in opnp4nb backend */
    if (WORKS_LIST.includes(option)) {
      setDeviceWork({
        id: deviceObj.id,
        parameters: { work: option, ...parameters },
      }).then((result) => {
        // Show snackbar if user set new work, but an error occured
        if (result.error) {
          setSnackbarWorkOpen(true);
        }
      });
    }

    if (option == DELETE) {
      //const id = deviceObj.id;

      deleteDevice(deviceObj.id);

      // Scheint nichts zu tun
      dispatch(setDeviceObj(null));
      //console.log("DELETE ", deviceObj);
    }

    //console.log("Handle Yes Default");
    /* Modal schließen */
    setOpenConfigDialog(false);
    setOpenOtherDialog(false);
    setOpenImageDialog(false);
  };

  const handleCloseModal = () => {
    setOpenConfigDialog(false);
    setOpenOtherDialog(false);
    setOpenImageDialog(false);
  };

  const handleOpenMenu = (event) => {
    /* is executed when the Menu is opend. event.current target sets the element where the menu is opened.
      This is is usually the icon with "..." */
    setAnchorEl(event.currentTarget);
  };

  const handleCloseMenu = (option) => {
    /* is execuited if the user clicks on the menu or somwhere else.
       Option is the option.value of the Menu item. 
       It is set if the user klicks an option. Otherwise option is undefined */

    // Menü ausblenden - egal was geklickt wurde, das Menü oder außerhalb
    setAnchorEl(null);

    setClickedOption(option);

    if (option === DEFAULT_CONFIG || option === NETBOX_CONFIG) {
      // Dialog einblenden
      setOpenConfigDialog(true);
    } else if (
      option === DELETE ||
      option === DEVICEINFO ||
      option === TOPOLOGY ||
      option == EXEC ||
      option == RELOAD ||
      option == WRITE_MEM ||
      option == WRITE_ERASE ||
      option == GET_RUNNING
    ) {
      // Dialog einblenden
      setOpenOtherDialog(true);
    } else if (option === IMAGE) {
      console.log("IMAGE");
      setOpenImageDialog(true);
    } else {
      // No option was clicked
      setOpenConfigDialog(false);
      setOpenOtherDialog(false);
      setOpenImageDialog(false);
      setClickedOption(null);
    }
  };

  const allowed_works = logged_on_user?.role?.works?.map((w) => w.work) ?? [];
  const visible_options = options.filter(
    (option) => option.value === DELETE || allowed_works.includes(option.value),
  );

  return (
    <>
      {/* Icon mit drei Punkten ... handleOpenMenu wird ausgeführt und das Menü an den drei Punkten geöffnet (setAnchorEl) geöffnet */}
      <IconButton id="long-button" onClick={handleOpenMenu}>
        <MoreVertIcon />
      </IconButton>

      {/* Dies ist das Modal Fenster welches eingeblendet wird wenn "Default
      Config" ausgewählt wird */}
      <ImageUpgradeDialog
        open={open_image_dialog}
        onYes={handleYes}
        onCancel={handleCloseModal}
        clicked_option={clicked_option}
        device_obj={deviceObj}
      />

      <DefaultConfigDialog
        open={open_config_dialog}
        onYes={handleYes}
        onCancel={handleCloseModal}
        clicked_option={clicked_option}
        device_id={deviceObj?.id}
      />
      <OtherDialog
        open={open_other_dialog}
        onYes={handleYes}
        onCancel={handleCloseModal}
        clicked_option={clicked_option}
        device_id={deviceObj?.id}
      />
      <Menu
        id="long-menu"
        anchorEl={anchorEl}
        open={open}
        onClose={handleCloseMenu}
        slotProps={{
          paper: {
            style: {
              maxHeight: ITEM_HEIGHT * options.length,
              width: "27ch",
            },
          },
          list: {
            "aria-labelledby": "long-button",
          },
        }}
      >
        {visible_options.map((option, index) => (
          <MenuItem
            key={option.label}
            onClick={() => handleCloseMenu(option.value)}
            divider={option.divider}
            disabled={
              deviceObj?.exists_in_netbox == false &&
              option.needs_netbox === true
            }
          >
            {option.label}
          </MenuItem>
        ))}
      </Menu>

      <MutationSnackbar
        open={snackBarWorkOpen}
        mutation_result={result_setDeviceWork}
        success_message=""
        error_message={
          result_setDeviceWork.error?.data?.detail?.message ?? "Unknown error!"
        }
        severity="error"
        onClose={handleCloseSnackbar}
      />
    </>
  );
}

export default LongMenu;
