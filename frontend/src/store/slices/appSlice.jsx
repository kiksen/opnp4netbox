import { createSlice } from "@reduxjs/toolkit";

export const appSlice = createSlice({
  name: "app",
  initialState: {
    selected_site_obj: null,
    selected_device_obj: null,
    selected_user_obj: null,
    selected_config_obj: null,
    // the config editor has unsaved changes - lives here and not in the editor
    // so that the config list can block a selection change
    config_is_dirty: false,
    logged_on_user: null,
    roles: [],
    token: null,
    // session ended by an expired/invalid token - login page shows a hint
    session_expired: false,
  },
  reducers: {
    setSiteObj: (state, action) => {
      state.selected_site_obj = action.payload;
    },
    setDeviceObj: (state, action) => {
      state.selected_device_obj = action.payload;
    },
    setUserObj: (state, action) => {
      state.selected_user_obj = action.payload;
    },
    setConfigObj: (state, action) => {
      state.selected_config_obj = action.payload;
    },
    setConfigDirty: (state, action) => {
      state.config_is_dirty = action.payload;
    },
    setLoggedOnUser: (state, action) => {
      state.logged_on_user = action.payload;
    },

    setRoles: (state, action) => {
      state.roles = action.payload;
    },
    setToken: (state, action) => {
      state.token = action.payload;
      state.session_expired = false;
    },
    sessionExpired: (state) => {
      state.token = null;
      state.logged_on_user = null;
      state.session_expired = true;
    },
    resetSession: (state) => {
      state.token = null;
      state.logged_on_user = null;
    },
  },
});

// Action creators are generated for each case reducer function
export const {
  increment,
  decrement,
  setSiteObj,
  setDeviceObj,
  setUserObj,
  setConfigObj,
  setConfigDirty,
  setLoggedOnUser,
  setRoles,
  setToken,
  sessionExpired,
  resetSession,
} = appSlice.actions;

export default appSlice.reducer;
