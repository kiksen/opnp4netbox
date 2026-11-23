import { createApi, fetchBaseQuery } from "@reduxjs/toolkit/query/react";

import { clearEntraSession, getAuthToken } from "../../auth/authToken.js";
import { apiUrl } from "../../msalConfig.js";
import { msalInstance } from "../../msalInstance.js";
import { sessionExpired } from "./appSlice.jsx";

const prepareHeaders = async (headers, { getState, extra }) => {
  // token is resolved in baseQueryWithReauth (extra.token) so it is fetched once
  const token = extra?.token ?? getState().app.token;
  if (token) headers.set("Authorization", `Bearer ${token}`);
  return headers;
};

const rawBaseQuery = (args, api, extraOptions) =>
  fetchBaseQuery({ baseUrl: apiUrl.api_url, prepareHeaders })(
    args,
    api,
    extraOptions,
  );

// single-flight: parallel requests fail at the same time, clean up only once
let expiring = null;
const endSession = (api) => {
  if (!expiring) {
    expiring = (async () => {
      try {
        await clearEntraSession();
      } catch (e) {
        console.error("Clearing MSAL cache failed:", e);
      }
      // flag + token reset -> MainLayout renders the login page
      api.dispatch(sessionExpired());
      // drop cached API data (e.g. /user/me)
      api.dispatch(pnpApi.util.resetApiState());
    })().finally(() => {
      expiring = null;
    });
  }
  return expiring;
};

// Adds the token to each request. On 401 the token is renewed once
// (Entra: forceRefresh, local tokens cannot be renewed) and the request is
// repeated. If that fails too, the session is over -> login page.
const baseQueryWithReauth = async (args, api, extraOptions) => {
  const localToken = api.getState().app.token;
  const hadSession =
    Boolean(localToken) || msalInstance.getAllAccounts().length > 0;

  let token = null;
  try {
    token = await getAuthToken(localToken);
  } catch (e) {
    // network problem while renewing - let the request fail normally
    console.warn("Token acquisition failed:", e);
  }
  if (hadSession && !token) {
    await endSession(api);
    return { error: { status: 401, data: "Session expired" } };
  }

  let result = await rawBaseQuery(
    args,
    { ...api, extra: { token } },
    extraOptions,
  );

  if (result.error?.status === 401 && hadSession) {
    let renewed = null;
    if (!localToken) {
      try {
        renewed = await getAuthToken(null, { forceRefresh: true });
      } catch (e) {
        console.warn("Token renewal failed:", e);
      }
    }
    if (renewed) {
      result = await rawBaseQuery(
        args,
        { ...api, extra: { token: renewed } },
        extraOptions,
      );
    }
    if (result.error?.status === 401) await endSession(api);
  }
  return result;
};

export const pnpApi = createApi({
  reducerPath: "pnpApi",
  baseQuery: baseQueryWithReauth,
  tagTypes: [
    "Devices",
    "Logs",
    "Users",
    "User",
    "EntraUsers",
    "Sites",
    "ExecResults",
    "Configs",
    "Config",
    "Flows",
    "TrustedCas",
    "DeviceTypes",
    "PnpIpFilter",
    "SiteAssignment",
  ],

  endpoints: (build) => ({
    getSites: build.query({
      query: () => `/site`,
      providesTags: ["Sites"],
    }),

    updateSiteSync: build.mutation({
      query: () => ({
        url: `/site/sync`,
        method: "PUT",
      }),
      invalidatesTags: ["Sites"],
    }),

    getDevices: build.query({
      query: (siteSlug) => `/site/${siteSlug}/devices`,
      providesTags: ["Devices"],
    }),
    deleteDevice: build.mutation({
      query: (id) => ({
        url: `/device/${id}`,
        method: "DELETE",
      }),
      invalidatesTags: ["Devices"],
    }),
    deleteDevices: build.mutation({
      // device_ids: [id, id, ...]
      query: (device_ids) => ({
        url: `/device/bulk`,
        method: "DELETE",
        body: device_ids,
      }),
      invalidatesTags: ["Devices"],
    }),
    // Device counts: one site, or all sites (admin) without slug. minutes is
    // the window for "online" (seen in the last minutes).
    getDeviceStats: build.query({
      query: ({ siteSlug, minutes }) =>
        siteSlug
          ? `/site/${siteSlug}/stats?minutes=${minutes}`
          : `/device/stats?minutes=${minutes}`,
    }),
    // Flows the logged-on user may start (menu), see GET /flows
    getFlows: build.query({
      query: () => `/flows`,
      providesTags: ["Flows"],
    }),
    // what the flow STACK_PRIO would do (current / target priority, commands)
    getStackPrioPreview: build.query({
      query: (id) => `/device/${id}/flow/STACK_PRIO/preview`,
      providesTags: ["Devices"],
    }),
    // parameters: optional list of step parameters, e.g. [{ work: "IMAGE", ... }]
    setDeviceFlow: build.mutation({
      query: ({ id, flow, parameters }) => ({
        url: `/device/${id}/flow/${flow}`,
        method: "PATCH",
        body: parameters?.length ? parameters : undefined,
      }),
      invalidatesTags: ["Devices"],
    }),
    setDevicesFlow: build.mutation({
      // start one flow on several devices: { flow, ids, parameters? }
      query: ({ flow, ids, parameters }) => ({
        url: `/device/bulk/flow`,
        method: "PATCH",
        body: { flow, ids, parameters },
      }),
      invalidatesTags: ["Devices"],
    }),
    // remove the flow of a device and set it back to idle
    resetDeviceFlow: build.mutation({
      query: (id) => ({
        url: `/device/${id}/flow`,
        method: "DELETE",
      }),
      invalidatesTags: ["Devices"],
    }),
    getDeviceLogs: build.query({
      query: (id) => `/device/${id}/logs`,
      providesTags: ["Logs"],
    }),
    getExecResults: build.query({
      // backend default is the last 10 results, newest first
      query: (id) => `/device/${id}/exec-results`,
      providesTags: ["ExecResults"],
    }),
    updateDeviceFix: build.mutation({
      query: () => ({
        url: `/device/fixlost`,
        method: "POST",
        body: {},
      }),
      invalidatesTags: ["Devices"],
    }),
    getDeviceTypes: build.query({
      query: () => `/devicetype`,
      providesTags: ["DeviceTypes"],
    }),
    getDeviceType: build.query({
      query: (deviceType) => `/devicetype/${deviceType}`,
      providesTags: ["DeviceTypes"],
    }),
    // reads firmware file / target version from netbox, the target version
    // also changes version_status of the devices
    syncDeviceTypes: build.mutation({
      query: () => ({
        url: `/devicetype/sync`,
        method: "PUT",
      }),
      invalidatesTags: ["DeviceTypes", "Devices"],
    }),
    getNetboxConfig: build.query({
      query: (id) => `/download/config/${id}`,
    }),

    getInfoConfig: build.query({
      query: () => `/info/config`,
    }),
    getUsers: build.query({
      query: () => `/user`,
      providesTags: ["Users"],
    }),
    getUser: build.query({
      query: (id) => `/user/${id}`,
      providesTags: ["User"],
    }),

    getEntraGroups: build.query({
      query: () => `/user/entra/groups`,
    }),
    getEntraUsers: build.query({
      query: (group) =>
        group
          ? `/user/entra/users?group=${encodeURIComponent(group)}`
          : `/user/entra/users`,
      providesTags: ["EntraUsers"],
    }),
    createEntraUser: build.mutation({
      query: (oid) => ({
        url: `/user/entra/${oid}`,
        method: "POST",
        body: {},
      }),
      invalidatesTags: ["Users", "EntraUsers"],
    }),
    getMe: build.query({
      query: () => `/user/me`,
    }),
    updateUserRole: build.mutation({
      query: ({ id, role }) => ({
        url: `/user/${id}/role/${role}`,
        method: "PATCH",
        body: {},
      }),
      // wenn die USer Rolle geändert wird, dann wird die ganze Userliste neu geholt damit die Tabellenansicht mit der aktuellen Rolle stimmt!
      invalidatesTags: ["Users"],
    }),
    updateUserSite: build.mutation({
      query: ({ id, site_slug }) => ({
        url: `/user/${id}/site/${site_slug}`,
        method: "PATCH",
        body: {},
      }),
      invalidatesTags: ["User", "Users"],
    }),
    deleteUserSite: build.mutation({
      query: ({ id, site_slug }) => ({
        url: `/user/${id}/site/${site_slug}`,
        method: "DELETE",
        body: {},
      }),
      invalidatesTags: ["User", "Users"],
    }),
    deleteUser: build.mutation({
      query: ({ id }) => ({
        url: `/user/${id}`,
        method: "DELETE",
        body: {},
      }),
      invalidatesTags: ["User", "Users"],
    }),
    getUserRoles: build.query({
      query: () => `/roles`,
    }),
    getSystemLogs: build.query({
      query: () => `/info/system/logs`,
    }),
    getSystemLogFiles: build.query({
      // lofiles | xmldumps -> exchange part of url
      query: ({ download_path }) => `/info/system/${download_path}`,
    }),
    resetPassword: build.mutation({
      query: ({ id, password_clear }) => ({
        url: `/user/${id}/password`,
        method: "PATCH",
        body: { password_clear: password_clear },
      }),
    }),
    createUser: build.mutation({
      query: (new_user) => ({
        url: `/user`,
        method: "POST",
        body: new_user,
      }),
      invalidatesTags: ["Users"],
    }),
    updateLogin: build.mutation({
      query: ({ username, password }) => ({
        url: `/login`,
        method: "PUT",
        body: { preferred_username: username, password_clear: password },
      }),
    }),

    getConfigs: build.query({
      query: () => `/config`,
      providesTags: ["Configs"],
    }),
    getConfig: build.query({
      query: (id) => `/config/${id}`,
      providesTags: ["Config"],
    }),
    createConfig: build.mutation({
      query: (new_config) => ({
        url: `/config`,
        method: "POST",
        body: new_config,
      }),
      invalidatesTags: ["Configs"],
    }),
    updateConfig: build.mutation({
      query: ({ id, name, description, content, is_default }) => ({
        url: `/config/${id}`,
        method: "PUT",
        body: { name, description, content, is_default },
      }),
      invalidatesTags: ["Configs", "Config"],
    }),
    deleteConfig: build.mutation({
      query: ({ id }) => ({
        url: `/config/${id}`,
        method: "DELETE",
      }),
      invalidatesTags: ["Configs", "Config"],
    }),

    getTrustedCas: build.query({
      query: () => `/trusted-cas`,
      providesTags: ["TrustedCas"],
    }),

    createTrustedCas: build.mutation({
      // body: { pem, name? }
      query: (body) => ({ url: `/trusted-cas`, method: "POST", body }),
      invalidatesTags: ["TrustedCas"],
    }),

    getPnpIpFilter: build.query({
      query: () => `/pnp-ip-filter`,
      providesTags: ["PnpIpFilter"],
    }),
    getSiteAssignment: build.query({
      query: () => "/site-assignment",
      providesTags: ["SiteAssignment"],
    }),
  }), // endpoints
}); // createApi

export const {
  useGetSitesQuery,
  useUpdateSiteSyncMutation,
  useGetDevicesQuery,
  useGetDeviceStatsQuery,
  useDeleteDeviceMutation,
  useDeleteDevicesMutation,
  useGetFlowsQuery,
  useGetStackPrioPreviewQuery,
  useSetDeviceFlowMutation,
  useSetDevicesFlowMutation,
  useResetDeviceFlowMutation,
  useUpdateDeviceFixMutation,
  useGetDeviceLogsQuery,
  useGetExecResultsQuery,
  useGetDeviceTypesQuery,
  useGetDeviceTypeQuery,
  useSyncDeviceTypesMutation,
  useGetNetboxConfigQuery,
  useGetInfoConfigQuery,
  useGetUsersQuery,
  useGetUserQuery,
  useGetMeQuery,
  useGetEntraGroupsQuery,
  useGetEntraUsersQuery,
  useCreateEntraUserMutation,
  useDeleteUserMutation,
  useGetUserRolesQuery,
  useUpdateUserSiteMutation,
  useDeleteUserSiteMutation,
  useUpdateUserRoleMutation,
  useGetSystemLogsQuery,
  useGetSystemLogFilesQuery,
  useUpdateLoginMutation,
  useResetPasswordMutation,
  useCreateUserMutation,
  useGetConfigsQuery,
  useGetConfigQuery,
  useCreateConfigMutation,
  useUpdateConfigMutation,
  useDeleteConfigMutation,
  useGetTrustedCasQuery,
  useCreateTrustedCasMutation,
  useGetPnpIpFilterQuery,
  useGetSiteAssignmentQuery,
} = pnpApi;
