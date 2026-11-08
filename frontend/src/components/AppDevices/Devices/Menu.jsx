import MoreVertIcon from "@mui/icons-material/MoreVert";
import IconButton from "@mui/material/IconButton";
import Menu from "@mui/material/Menu";
import MenuItem from "@mui/material/MenuItem";
import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import {
  DEFAULT_CONFIG,
  DELETE,
  IMAGE,
  NETBOX_CONFIG,
  STACK_PRIO,
} from "../../../constants.js";
import {
  useDeleteDeviceMutation,
  useGetFlowsQuery,
  useSetDeviceFlowMutation,
} from "../../../store/slices/apiSlice.jsx";
import { setDeviceObj } from "../../../store/slices/appSlice.jsx";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar.jsx";
import DefaultConfigDialog from "./dialog_config.jsx";
import ImageUpgradeDialog from "./dialog_image.jsx";
import OtherDialog from "./dialog_other.jsx";
import StackPrioDialog from "./dialog_stack_prio.jsx";

// Not a flow: removes the device from the database (always shown)
const DELETE_OPTION = {
  name: DELETE,
  label: "Delete device from DB",
  description:
    "Device will be deleted from database. If the device contacts opnp4nb again it will be created in the database and also in netbox.",
  needs_netbox: false,
};

const ITEM_HEIGHT = 48;

export function LongMenu() {
  // anchorEl wird gesetzt wenn man irgendwo klickt also "not null"
  const [anchorEl, setAnchorEl] = useState(null);
  // dann wird das Menü geöffnet
  const open = Boolean(anchorEl);

  const dispatch = useDispatch();
  const deviceObj = useSelector((state) => state.app.selected_device_obj);
  const siteObj = useSelector((state) => state.app.selected_site_obj);

  // flows the user may start, already sorted by group and order
  const { data: flows = [] } = useGetFlowsQuery();

  const [setDeviceFlow, result_setDeviceFlow] = useSetDeviceFlowMutation();
  const [snackBarWorkOpen, setSnackbarWorkOpen] = useState(false);

  const [deleteDevice, result_DeleteDevice] = useDeleteDeviceMutation();

  const [clicked_option, setClickedOption] = useState(null);

  // öffnen des Send Default Config Dialoges
  const [open_config_dialog, setOpenConfigDialog] = useState(false);
  const [open_other_dialog, setOpenOtherDialog] = useState(false);
  const [open_image_dialog, setOpenImageDialog] = useState(false);
  const [open_stack_prio_dialog, setOpenStackPrioDialog] = useState(false);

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

    /* if clicked option is a flow (see GET /flows) in opnp4nb backend */
    if (flows.some((flow) => flow.name === option)) {
      // parameters belong to the step with the same name as the flow
      const step_parameters =
        Object.keys(parameters).length > 0
          ? [{ work: option, ...parameters }]
          : undefined;

      setDeviceFlow({
        id: deviceObj.id,
        flow: option,
        parameters: step_parameters,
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
    setOpenStackPrioDialog(false);
  };

  const handleCloseModal = () => {
    setOpenConfigDialog(false);
    setOpenOtherDialog(false);
    setOpenImageDialog(false);
    setOpenStackPrioDialog(false);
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

    // onClose of the MUI menu passes the event, not an option name
    if (typeof option !== "string") option = null;

    setClickedOption(option);

    if (option === DEFAULT_CONFIG || option === NETBOX_CONFIG) {
      // Dialog einblenden
      setOpenConfigDialog(true);
    } else if (option === IMAGE) {
      setOpenImageDialog(true);
    } else if (option === STACK_PRIO) {
      setOpenStackPrioDialog(true);
    } else if (option) {
      // all other flows (and DELETE): generic confirmation dialog
      setOpenOtherDialog(true);
    } else {
      // No option was clicked
      setOpenConfigDialog(false);
      setOpenOtherDialog(false);
      setOpenImageDialog(false);
      setOpenStackPrioDialog(false);
      setClickedOption(null);
    }
  };

  // flows that only make sense for a stack are hidden for all other devices
  const menu_options = [
    ...flows.filter((flow) => !flow.needs_stack || deviceObj?.is_stack),
    DELETE_OPTION,
  ];
  const clicked_flow = menu_options.find((o) => o.name === clicked_option);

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

      <StackPrioDialog
        open={open_stack_prio_dialog}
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
        title={
          clicked_flow
            ? `${clicked_flow.label}?`
            : `Unknown option ${clicked_option}`
        }
        description={clicked_flow?.description ?? ""}
      />
      <Menu
        id="long-menu"
        anchorEl={anchorEl}
        open={open}
        onClose={handleCloseMenu}
        slotProps={{
          paper: {
            style: {
              maxHeight: ITEM_HEIGHT * menu_options.length,
              width: "27ch",
            },
          },
          list: {
            "aria-labelledby": "long-button",
          },
        }}
      >
        {menu_options.map((option, index) => (
          <MenuItem
            key={option.name}
            onClick={() => handleCloseMenu(option.name)}
            // divider before an item if the group changes (DELETE is its own group)
            divider={
              index < menu_options.length - 1 &&
              menu_options[index + 1].group !== option.group
            }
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
        mutation_result={result_setDeviceFlow}
        success_message=""
        error_message={
          result_setDeviceFlow.error?.data?.detail?.message ?? "Unknown error!"
        }
        severity="error"
        onClose={handleCloseSnackbar}
      />
    </>
  );
}

export default LongMenu;
