import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";

import { useGetPnpIpFilterQuery } from "../../store/slices/apiSlice";
import ErrorMessage from "../Message/ErrorMessage.jsx";

const EMPTY = "–";

const yamlValue = (v) =>
  typeof v === "string" && /^[\w./-]+$/.test(v) ? v : JSON.stringify(v);

// NetBox filters are flat (key: scalar or list), so a tiny renderer is enough
const toYaml = (filters) =>
  filters
    .map((f) =>
      Object.entries(f)
        .map(([k, v], i) => `${i === 0 ? "- " : "  "}${k}: ${yamlValue(v)}`)
        .join("\n"),
    )
    .join("\n");

function IpFilter() {
  const { data, error, isError, isLoading } = useGetPnpIpFilterQuery();

  if (isError) return <ErrorMessage error={error} />;
  if (isLoading) return <Typography>Loading...</Typography>;

  const rows = [
    ...(data?.include ?? []).map((n) => ({ ...n, type: "Include" })),
    ...(data?.exclude ?? []).map((n) => ({ ...n, type: "Exclude" })),
  ];

  return (
    <Box
      sx={(theme) => ({
        overflow: "auto",
        flex: { xs: "1 1 auto", md: "2.5 1 0" },
        border: "1px solid",
        borderColor: theme.palette.divider,
        borderRadius: 2,
        m: 2,
        p: 2,
      })}
    >
      <Typography variant="h6">IP filter for /pnp/</Typography>

      {!data?.filter_enabled && (
        <Alert severity="info" sx={{ my: 1 }}>
          IP filter disabled
        </Alert>
      )}
      {data?.filter_enabled && !data.loaded && (
        <Alert severity="warning" sx={{ my: 1 }}>
          Filter active but no prefixes loaded: all requests to /pnp/ are denied
        </Alert>
      )}
      {data?.filter_enabled && data.loaded && (
        <Alert severity="success" sx={{ my: 1 }}>
          IP filter active, loaded at{" "}
          {data.loaded_at ? new Date(data.loaded_at).toLocaleString() : EMPTY}
        </Alert>
      )}

      {data?.filters?.length > 0 && (
        <>
          <Typography variant="subtitle2" sx={{ mt: 2 }}>
            Configured filters
          </Typography>
          <Box
            component="pre"
            sx={{
              fontFamily: "monospace",
              bgcolor: "action.hover",
              borderRadius: 1,
              p: 1.5,
              my: 1,
              overflow: "auto",
            }}
          >
            {toYaml(data.filters)}
          </Box>
        </>
      )}

      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>Type</TableCell>
            <TableCell>Prefix</TableCell>
            <TableCell>Site</TableCell>
            <TableCell>Role</TableCell>
            <TableCell>VLAN</TableCell>
            <TableCell>Status</TableCell>
            <TableCell>Tenant</TableCell>
            <TableCell>Description</TableCell>
            <TableCell>Source filter</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((n) => {
            const source = JSON.stringify(n.source_filter);
            return (
              <TableRow key={`${n.type}-${n.prefix}-${source}`}>
                <TableCell>
                  <Chip
                    size="small"
                    label={n.type}
                    color={n.type === "Include" ? "success" : "error"}
                    variant="outlined"
                  />
                </TableCell>
                <TableCell sx={{ fontFamily: "monospace" }}>
                  {n.prefix}
                </TableCell>
                <TableCell>{n.site ?? EMPTY}</TableCell>
                <TableCell>{n.role ?? EMPTY}</TableCell>
                <TableCell>
                  {n.vlan_vid != null
                    ? `${n.vlan_vid}${n.vlan_name ? ` (${n.vlan_name})` : ""}`
                    : EMPTY}
                </TableCell>
                <TableCell>{n.status ?? EMPTY}</TableCell>
                <TableCell>{n.tenant ?? EMPTY}</TableCell>
                <TableCell>{n.description || EMPTY}</TableCell>
                <TableCell sx={{ fontFamily: "monospace" }} title={source}>
                  {source}
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </Box>
  );
}

export default IpFilter;
