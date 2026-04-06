import { PublicClientApplication } from "@azure/msal-browser";
import { msalConfig, loginRequest,apiUrl} from "./msalConfig";


async function loadConfig() {
  const response = await fetch("/config.json");
  const config_data = await response.json();
  return config_data;
}

// load config date from webserver to configure msal at runtime
const data = await loadConfig();

msalConfig.auth.clientId = data.entra_app_id;
msalConfig.auth.authority = msalConfig.auth.authority + data.entra_tenant_id;
msalConfig.auth.redirectUri = data.redirect_url;
loginRequest.scopes = data.scopes;

apiUrl.api_url = data.api_url;

//console.log(msalConfig);

// create msalInstance externally so it can be used in apiSlice to aquire tokens if needed
export const msalInstance = new PublicClientApplication(msalConfig);
