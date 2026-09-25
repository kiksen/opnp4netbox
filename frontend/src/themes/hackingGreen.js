// theme/hackingGreen.ts
import { createTheme } from "@mui/material/styles";

const hackingGreen = createTheme({
  palette: {
    mode: "dark",
    background: {
      default: "#0a0f0a",
      paper: "#050d05",
    },
    primary: {
      main: "#00ff41",
      dark: "#00cc33",
      light: "#33ff66",
      contrastText: "#0a0f0a",
    },
    secondary: {
      main: "#00cc33",
      dark: "#007a1f",
      light: "#00ff41",
      contrastText: "#0a0f0a",
    },
    error: {
      main: "#ff4422",
      dark: "#cc2200",
    },
    warning: {
      main: "#ffcc00",
      dark: "#ccaa00",
    },
    success: {
      main: "#00ff41",
    },
    text: {
      primary: "#00ff41",
      secondary: "#00b32a",
      disabled: "#1a4a1a",
    },
    divider: "#0d2d0d",
  },

  typography: {
    fontFamily: '"Share Tech Mono", "Courier New", monospace',
    h1: {
      fontFamily: '"Orbitron", monospace',
      fontWeight: 700,
      color: "#00ff41",
      letterSpacing: "1px",
    },
    h2: {
      fontFamily: '"Orbitron", monospace',
      fontWeight: 400,
      color: "#00cc33",
    },
    h3: {
      fontFamily: '"Orbitron", monospace',
      color: "#00cc33",
    },
    h4: { fontFamily: '"Orbitron", monospace', color: "#00b32a" },
    h5: { fontFamily: '"Orbitron", monospace', color: "#00b32a" },
    h6: { fontFamily: '"Orbitron", monospace', color: "#007a1f" },
    body1: { color: "#00b32a", lineHeight: 1.7 },
    body2: { color: "#007a1f" },
    caption: { color: "#007a1f" },
    button: { letterSpacing: "1px", textTransform: "uppercase" },
  },

  shape: {
    borderRadius: 2,
  },

  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: {
          backgroundColor: "#0a0f0a",
          color: "#00ff41",
          scrollbarColor: "#00cc33 #050d05",
          "&::-webkit-scrollbar": { width: 6 },
          "&::-webkit-scrollbar-thumb": {
            background: "#00cc33",
            borderRadius: 2,
          },
        },
      },
    },

    MuiButton: {
      styleOverrides: {
        root: {
          fontFamily: '"Share Tech Mono", monospace',
          borderRadius: 2,
          transition: "all 0.15s",
        },
        contained: {
          backgroundColor: "transparent",
          border: "1px solid #00ff41",
          color: "#00ff41",
          boxShadow: "none",
          "&:hover": {
            backgroundColor: "rgba(0,255,65,0.12)",
            boxShadow: "0 0 8px rgba(0,255,65,0.3)",
          },
        },
        outlined: {
          borderColor: "#00cc33",
          color: "#00cc33",
          "&:hover": {
            backgroundColor: "rgba(0,255,65,0.08)",
            borderColor: "#00ff41",
          },
        },
        text: {
          color: "#00b32a",
          "&:hover": { backgroundColor: "rgba(0,255,65,0.06)" },
        },
      },
    },

    MuiOutlinedInput: {
      styleOverrides: {
        root: {
          fontFamily: '"Share Tech Mono", monospace',
          borderRadius: 2,
          "& .MuiOutlinedInput-notchedOutline": {
            borderColor: "#00cc33",
          },
          "&:hover .MuiOutlinedInput-notchedOutline": {
            borderColor: "#00ff41",
          },
          "&.Mui-focused .MuiOutlinedInput-notchedOutline": {
            borderColor: "#00ff41",
            boxShadow: "0 0 0 2px rgba(0,255,65,0.15)",
          },
        },
        input: {
          color: "#00ff41",
          caretColor: "#00ff41",
          "&::placeholder": { color: "#007a1f", opacity: 1 },
        },
      },
    },

    MuiInputLabel: {
      styleOverrides: {
        root: {
          color: "#007a1f",
          "&.Mui-focused": { color: "#00ff41" },
        },
      },
    },

    MuiCard: {
      styleOverrides: {
        root: {
          backgroundColor: "#050d05",
          border: "1px solid #00cc33",
          borderRadius: 2,
          boxShadow: "none",
        },
      },
    },

    MuiDivider: {
      styleOverrides: {
        root: { borderColor: "#0d2d0d" },
      },
    },

    MuiChip: {
      styleOverrides: {
        root: {
          fontFamily: '"Share Tech Mono", monospace',
          borderRadius: 2,
          fontSize: 12,
          letterSpacing: "0.5px",
          textTransform: "uppercase",
        },
        outlined: {
          borderColor: "#00cc33",
          color: "#00cc33",
        },
        filled: {
          backgroundColor: "rgba(0,255,65,0.08)",
          color: "#00ff41",
        },
      },
    },

    MuiSwitch: {
      styleOverrides: {
        switchBase: {
          color: "#007a1f",
          "&.Mui-checked": {
            color: "#00ff41",
            "& + .MuiSwitch-track": {
              backgroundColor: "rgba(0,255,65,0.3)",
            },
          },
        },
        track: {
          backgroundColor: "#0d2d0d",
          borderRadius: 2,
        },
      },
    },

    MuiLinearProgress: {
      styleOverrides: {
        root: {
          borderRadius: 2,
          backgroundColor: "#0d1f0d",
          border: "1px solid #003d0f",
        },
        bar: {
          backgroundColor: "#00ff41",
          borderRadius: 1,
        },
      },
    },

    MuiTableHead: {
      styleOverrides: {
        root: {
          "& .MuiTableCell-head": {
            color: "#007a1f",
            borderBottom: "1px solid #00cc33",
            fontFamily: '"Share Tech Mono", monospace',
            letterSpacing: "1px",
          },
        },
      },
    },

    MuiTableBody: {
      styleOverrides: {
        root: {
          "& .MuiTableCell-body": {
            color: "#00b32a",
            borderBottom: "1px solid #0d1f0d",
          },
          "& .MuiTableRow-root:hover .MuiTableCell-body": {
            backgroundColor: "rgba(0,255,65,0.04)",
            color: "#00ff41",
          },
        },
      },
    },

    MuiAlert: {
      styleOverrides: {
        root: {
          borderRadius: 2,
          fontFamily: '"Share Tech Mono", monospace',
        },
        standardSuccess: {
          backgroundColor: "rgba(0,255,65,0.04)",
          border: "1px solid #00cc33",
          borderLeft: "3px solid #00ff41",
          color: "#00cc33",
        },
      },
    },

    MuiTooltip: {
      styleOverrides: {
        tooltip: {
          fontFamily: '"Share Tech Mono", monospace',
          backgroundColor: "#050d05",
          border: "1px solid #00cc33",
          color: "#00ff41",
          borderRadius: 2,
          fontSize: 12,
        },
      },
    },
  },
});

export default hackingGreen;
