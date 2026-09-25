import { createTheme } from "@mui/material/styles";

//const shared: ThemeOptions = {
const shared = {
  typography: {
    fontFamily: "'Share Tech Mono', monospace",
    h1: {
      fontFamily: "'Orbitron', monospace",
      fontWeight: 700,
      letterSpacing: "0.05em",
    },
    h2: {
      fontFamily: "'Orbitron', monospace",
      fontWeight: 400,
      letterSpacing: "0.08em",
    },
    button: { textTransform: "uppercase", letterSpacing: "0.12em" },
  },
  shape: { borderRadius: 2 },
};

export const darkAdmimTheme = createTheme({
  ...shared,
  palette: {
    mode: "dark",
    primary: { main: "#00FF88", light: "#00CC6A", dark: "#003D1F" },
    error: { main: "#FF3B3B" },
    warning: { main: "#FFB800" },
    info: { main: "#00AAFF" },
    background: { default: "#0A0E0A", paper: "#0D120D" },
    text: { primary: "#00FF88", secondary: "#00CC6A", disabled: "#2A4A2A" },
    divider: "#1A2E1A",
  },
});

export const lightAdminTheme = createTheme({
  ...shared,
  palette: {
    mode: "light",
    primary: { main: "#1A7A40", light: "#2EAD5C", dark: "#0D4A26" },
    error: { main: "#C0392B" },
    warning: { main: "#8A5A00" },
    info: { main: "#0066CC" },
    background: { default: "#F5F7F0", paper: "#FFFFFF" },
    text: { primary: "#1A2E1A", secondary: "#4A6A4A", disabled: "#A0B8A0" },
    divider: "#C8D4C0",
  },
});
