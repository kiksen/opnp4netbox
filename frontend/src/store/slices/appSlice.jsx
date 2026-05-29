import { createSlice } from "@reduxjs/toolkit";

export const appSlice = createSlice({
  name: "app",
  initialState: {
    selected_site_obj: null,
    selected_device_obj: null,
    selected_user_obj: null,
    logged_on_user: null,
    roles: [],
    token: null,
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
    setLoggedOnUser: (state, action) => {
      state.logged_on_user = action.payload;
    },

    setRoles: (state, action) => {
      state.roles = action.payload;
    },
    setToken: (state, action) => {
      state.token = action.payload;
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
  setLoggedOnUser,
  setRoles,
  setToken,
} = appSlice.actions;

export default appSlice.reducer;
