import { createApi, fetchBaseQuery } from "@reduxjs/toolkit/query/react";
import { msalInstance } from "../../msalInstance.js";
import { loginRequest, apiUrl } from "../../msalConfig.js";

export const pnpApi = createApi({
  reducerPath: "pnpApi",
  baseQuery: fetchBaseQuery({
    //baseUrl: "http://127.0.0.1:8000/",
    baseUrl: apiUrl.api_url,

    //baseUrl: window.__CONFIG__.api_url,
    //prepareHeaders: (headers, { getState }) => {

    prepareHeaders: async (headers, { getState }) => {
      //const token = getState().app.token;
      const accounts = msalInstance.getAllAccounts();

      //console.log(accounts[0]);

      if (accounts.length === 0) return headers;

      try {
        //const account = msalInstance.getActiveAccount();
        const result = await msalInstance.acquireTokenSilent({
          account: accounts[0],
          ...loginRequest,
        });
        //console.log("Aquired idtoken", result);
        headers.set("Authorization", `Bearer ${result.accessToken}`);
      } catch (e) {
        //console.log("Error Token aquire ", e);
        if (e instanceof InteractionRequiredAuthError) {
          // optional: redirect / popup login
          msalInstance.acquireTokenRedirect(loginRequest);
        }
      }
      return headers;
    },
  }),
  tagTypes: ["Devices", "Logs", "Users", "User", "Sites"],
  endpoints: (build) => ({
    getSites: build.query({
      query: () => `/site/`,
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
      query: (siteSlug) => `/device/${siteSlug}`,
      providesTags: ["Devices"],
    }),
    deleteDevice: build.mutation({
      query: (id) => ({
        url: `/device/id/${id}`,
        method: "DELETE",
      }),
      invalidatesTags: ["Devices"],
    }),
    updateDeviceWork: build.mutation({
      query: ({ id, work }) => ({
        url: `/device/id/${id}/work/${work}`,
        method: "PUT",
        body: {},
      }),
      invalidatesTags: ["Devices"],
    }),
    getDeviceLogs: build.query({
      query: (id) => `/device/id/${id}/logs`,
      providesTags: ["Logs"],
    }),
    updateDeviceFix: build.mutation({
      query: () => ({
        url: `/device/fixlost`,
        method: "PUT",
        body: {},
      }),
      invalidatesTags: ["Devices"],
    }),
    getDefaultConfig: build.query({
      query: () => `/download/default`,
    }),
    getNetboxConfig: build.query({
      query: (id) => `/download/config/id/${id}`,
    }),

    getInfoConfig: build.query({
      query: () => `/info/config`,
    }),
    getUsers: build.query({
      query: () => `/user/`,
      providesTags: ["Users"],
    }),
    getUser: build.query({
      query: (id) => `/user/id/${id}`,
      providesTags: ["User"],
    }),

    updateUserRole: build.mutation({
      query: ({ id, role }) => ({
        url: `/user/id/${id}/role/${role}`,
        method: "PUT",
        body: {},
      }),
      // wenn die USer Rolle geändert wird, dann wird die ganze Userliste neu geholt damit die Tabellenansicht mit der aktuellen Rolle stimmt!
      invalidatesTags: ["Users"],
    }),
    updateUserSite: build.mutation({
      query: ({ id, site_slug }) => ({
        url: `/user/id/${id}/site/${site_slug}`,
        method: "PUT",
        body: {},
      }),
      invalidatesTags: ["User"],
    }),
    deleteUserSite: build.mutation({
      query: ({ id, site_slug }) => ({
        url: `/user/id/${id}/site/${site_slug}`,
        method: "DELETE",
        body: {},
      }),
      invalidatesTags: ["User"],
    }),
    deleteUser: build.mutation({
      query: ({ id }) => ({
        url: `/user/id/${id}`,
        method: "DELETE",
        body: {},
      }),
      invalidatesTags: ["User", "Users"],
    }),
    getUserRoles: build.query({
      query: () => `/user/roles`,
    }),
    getSystemLogs: build.query({
      query: () => `/info/system/logs`,
    }),
    getSystemLogFiles: build.query({
      query: () => `info/system/logfiles`,
    }),
  }), // endpoints
}); // createApi

export const {
  useGetSitesQuery,
  useUpdateSiteSyncMutation,
  useGetDevicesQuery,
  useDeleteDeviceMutation,
  useUpdateDeviceWorkMutation,
  useUpdateDeviceFixMutation,
  useGetDeviceLogsQuery,
  useGetDefaultConfigQuery,
  useGetNetboxConfigQuery,
  useGetInfoConfigQuery,
  useGetUsersQuery,
  useGetUserQuery,
  useDeleteUserMutation,
  useGetUserRolesQuery,
  useUpdateUserSiteMutation,
  useDeleteUserSiteMutation,
  useUpdateUserRoleMutation,
  useGetSystemLogsQuery,
  useGetSystemLogFilesQuery,
} = pnpApi;
