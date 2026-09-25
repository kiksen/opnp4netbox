import { InteractionRequiredAuthError } from "@azure/msal-browser";
import { createApi, fetchBaseQuery } from "@reduxjs/toolkit/query/react";

import { apiUrl, loginRequest } from "../../msalConfig.js";
import { msalInstance } from "../../msalInstance.js";

const prepareHeaders = async (headers, { getState }) => {
  const state = getState();
  const token = state.app.token;

  // is called for each request
  const accounts = msalInstance.getAllAccounts();

  // if not tokens are know, no headers
  if (accounts.length === 0 && token === null) return headers;

  // if a local token is used:
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);

    return headers;
  }

  // try entra
  try {
    const result = await msalInstance.acquireTokenSilent({
      account: accounts[0],
      ...loginRequest,
    });
    headers.set("Authorization", `Bearer ${result.accessToken}`);
  } catch (e) {
    if (e instanceof InteractionRequiredAuthError) {
      msalInstance.acquireTokenRedirect(loginRequest);
    }
  }
  return headers;
};

const dynamicFetchBaseQuery = (args, api, extraOptions) => {
  return fetchBaseQuery({ baseUrl: apiUrl.api_url, prepareHeaders })(
    args,
    api,
    extraOptions,
  );
};
export const pnpApi = createApi({
  reducerPath: "pnpApi",
  baseQuery: dynamicFetchBaseQuery,
  tagTypes: [
    "Devices",
    "Logs",
    "Users",
    "User",
    "Sites",
    "ExecResults",
    "Configs",
    "Config",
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
    updateDeviceWork: build.mutation({
      query: ({ id, work }) => ({
        url: `/device/${id}/work/${work}`,
        method: "PATCH",
        body: {},
      }),
      invalidatesTags: ["Devices"],
    }),
    // WorkType discriminator pattern: parameters is the work-specific payload
    // (e.g. { work: "RELOAD", save_config: true }), or null to reset to idle (BYE).
    setDeviceWork: build.mutation({
      query: ({ id, parameters }) => ({
        url: `/device/${id}`,
        method: "PATCH",
        body: { id, parameters },
      }),
      invalidatesTags: ["Devices"],
    }),
    setDevicesWork: build.mutation({
      // work_types: [{ id, parameters }, ...]
      query: (work_types) => ({
        url: `/device/bulk`,
        method: "PATCH",
        body: work_types,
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
    }),
    getDeviceType: build.query({
      query: (deviceType) => `/devicetype/${deviceType}`,
    }),
    getDefaultConfig: build.query({
      query: () => `/download/default`,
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
      query: ({ id, name, description, content }) => ({
        url: `/config/${id}`,
        method: "PUT",
        body: { name, description, content },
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
  }), // endpoints
}); // createApi

export const {
  useGetSitesQuery,
  useUpdateSiteSyncMutation,
  useGetDevicesQuery,
  useDeleteDeviceMutation,
  useDeleteDevicesMutation,
  useUpdateDeviceWorkMutation,
  useSetDeviceWorkMutation,
  useSetDevicesWorkMutation,
  useUpdateDeviceFixMutation,
  useGetDeviceLogsQuery,
  useGetExecResultsQuery,
  useGetDeviceTypesQuery,
  useGetDeviceTypeQuery,
  useGetDefaultConfigQuery,
  useGetNetboxConfigQuery,
  useGetInfoConfigQuery,
  useGetUsersQuery,
  useGetUserQuery,
  useGetMeQuery,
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
} = pnpApi;
