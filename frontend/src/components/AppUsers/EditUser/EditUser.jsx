import { useDispatch, useSelector } from "react-redux";

import InfoMessage from "../../Message/InfoMessage.jsx";
import DeleteUser from "./DeleteUser.jsx";
import EditUserRole from "./EditUserRole.jsx";
import EditUserSites from "./EditUserSites.jsx";
import ResetPassword from "./ResetPassword.jsx";

const EditUser = () => {
  /* Shows one device table entry */
  const dispatch = useDispatch();
  const roles = useSelector((state) => state.app.roles);
  const userObj = useSelector((state) => state.app.selected_user_obj);

  if (!userObj) {
    return <InfoMessage message="No user selected" severity="info" />;
  }
  return (
    <>
      <EditUserRole />
      <EditUserSites />
      <DeleteUser />
      <ResetPassword />
    </>
  );
};

export default EditUser;
