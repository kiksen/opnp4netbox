import { InteractionRequiredAuthError } from "@azure/msal-browser";

import { loginRequest } from "../msalConfig.js";
import { msalInstance } from "../msalInstance.js";

// Returns the bearer token for the current session or null.
// local token (redux) wins, otherwise the Entra token is acquired silently -
// MSAL renews it via refresh token if needed. null means: no usable session,
// the caller has to end the session. Network errors are re-thrown on purpose,
// they must not log the user out.
export async function getAuthToken(localToken, { forceRefresh = false } = {}) {
  if (localToken) return localToken;

  const accounts = msalInstance.getAllAccounts();
  if (accounts.length === 0) return null;

  try {
    const result = await msalInstance.acquireTokenSilent({
      account: accounts[0],
      forceRefresh,
      ...loginRequest,
    });
    return result.accessToken;
  } catch (e) {
    if (
      e instanceof InteractionRequiredAuthError ||
      e?.name === "BrowserAuthError" ||
      e?.name === "ClientAuthError"
    ) {
      return null;
    }
    throw e;
  }
}

// Drops all Entra accounts and tokens from the MSAL cache without a redirect
// to the Entra logout page.
export async function clearEntraSession() {
  const accounts = msalInstance.getAllAccounts();
  for (const account of accounts) {
    await msalInstance.clearCache({ account });
  }
}
