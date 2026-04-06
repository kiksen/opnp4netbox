import "@fontsource/roboto/300.css";
import "@fontsource/roboto/400.css";
import "@fontsource/roboto/500.css";
import "@fontsource/roboto/700.css";

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import store from "./store/store.jsx";
import { Provider } from "react-redux";
import { createTheme, ThemeProvider } from "@mui/material/styles";
import CssBaseline from "@mui/material/CssBaseline";
import { BrowserRouter } from "react-router-dom";
import { msalInstance } from "./msalInstance.js";
import { MsalProvider } from "@azure/msal-react";
import { darkAdmimTheme, lightAdminTheme } from "./themes/adminGreen.js";

//import hackingGreen from "./themes/hackingGreen.js";
// const theme = createTheme({
//   cssVariables: true,
//   components: {
//     MuiButton: {
//       defaultProps: {
//         variant: "contained",
//       },
//     },
//   },
// });

const root = createRoot(document.getElementById("root"));
root.render(
  <StrictMode>
    <Provider store={store}>
      <MsalProvider instance={msalInstance}>
        <ThemeProvider theme={lightAdminTheme}>
          <CssBaseline />
          <BrowserRouter>
            <App />
          </BrowserRouter>
        </ThemeProvider>
      </MsalProvider>
    </Provider>
  </StrictMode>,
);
