import Box from "@mui/material/Box";
import { Typography } from "@mui/material";
import { Stack } from "@mui/material";

function TopologyElement({ element }) {
  if (!element) return null;

  const { local, remote } = element;

  const renderSection = (titleColor, data) => {
    if (!data) return null;

    const { interface: iface, ...rest } = data;
    console.log(data);
    return (
      <>
        <Box
          sx={{
            p: 2,
            borderLeft: `6px solid ${titleColor}`,
          }}
        >
          <Typography variant="h6" sx={{ color: titleColor }}>
            {iface}
          </Typography>
          {/* Restliche Felder eingerückt */}
          <Box sx={{ ml: 2, mt: 1 }}>
            <Stack spacing={0.5}>
              {Object.entries(rest).map(([key, value]) => (
                <Typography key={key} variant="body2">
                  <strong>{key}:</strong>{" "}
                  {typeof value === "string" && value.includes("\n")
                    ? value
                        .split("\n")
                        .map((line, i) => <div key={i}>{line}</div>)
                    : value}
                </Typography>
              ))}
            </Stack>
          </Box>
        </Box>
      </>
    );
  };

  return (
    <Box sx={{ mb: 4 }}>
      {/* Local (grün) */}
      {renderSection("#2e7d32", local)}

      <Box sx={{ height: 12 }} />

      {/* Remote (blau) */}
      {renderSection("#1565c0", remote)}
    </Box>
  );
}

export default TopologyElement;
