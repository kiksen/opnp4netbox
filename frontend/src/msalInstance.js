import { PublicClientApplication } from "@azure/msal-browser";

import { apiUrl, login_options, loginRequest, msalConfig } from "./msalConfig";

export let msalInstance = null;

export async function initializeMsal(data) {
  msalConfig.auth.clientId = data.entra_app_id;
  msalConfig.auth.authority = msalConfig.auth.authority + data.entra_tenant_id;
  msalConfig.auth.redirectUri = data.redirect_url;
  loginRequest.scopes = data.scopes;
  apiUrl.api_url = data.api_url;
  login_options.entra_login = data.entra_login;
  login_options.local_login = data.local_login;

  msalInstance = new PublicClientApplication(msalConfig);
  await msalInstance.initialize();
}
