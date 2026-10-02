import { useMsal } from "@azure/msal-react";
import { useDispatch } from "react-redux";

import { pnpApi } from "../../store/slices/apiSlice";
import { resetSession } from "../../store/slices/appSlice";

// Shared logout logic - used by the navbar and the access pending page
export default function useLogout() {
  const dispatch = useDispatch();
  const { instance } = useMsal();

  return () => {
    // Clears local-login session state regardless of auth method; a no-op
    // if no local token was ever set.
    dispatch(resetSession());

    // Drop cached API data (e.g. /user/me) so it can't leak into the next session.
    dispatch(pnpApi.util.resetApiState());

    // Only touch MSAL if an Entra session actually exists.
    // Uses redirect (not popup) to match the loginRedirect flow in Entra.jsx.
    if (instance.getAllAccounts().length > 0) {
      instance.logoutRedirect().catch((err) => {
        console.error("MSAL logout failed:", err);
      });
    }
  };
}
