import Alert from "@mui/material/Alert";
import AlertTitle from "@mui/material/AlertTitle";
import Box from "@mui/material/Box";
import { alpha } from "@mui/material/styles";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";

import { useGetSiteAssignmentQuery } from "../../store/slices/apiSlice";
import ErrorMessage from "../Message/ErrorMessage.jsx";
import { toYaml } from "./toYaml.js";

const EMPTY = "–";
const missingRowColor = (theme) => alpha(theme.palette.error.main, 0.08);

function SiteCell({ site }) {
  if (site) return <TableCell>{site}</TableCell>;
  return (
    <TableCell sx={{ color: "error.main", fontWeight: "bold" }}>
      No site scope
    </TableCell>
  );
}

function Summary({ data, missing }) {
  const total = data.networks.length;
  const defaultSite = data.default_site ? ` "${data.default_site}"` : "";

  if (Object.keys(data.filter).length === 0) {
    return (
      <Alert severity="info" sx={{ my: 1 }}>
        No filter configured, {data.total} prefixes found. Set
        NETBOX__SITE_PREFIX_FILTER to check their site scope.
      </Alert>
    );
  }
  if (total === 0 && data.errors.length === 0) {
    return (
      <Alert severity="warning" sx={{ my: 1 }}>
        No prefixes match the filter
      </Alert>
    );
  }
  if (missing > 0) {
    return (
      <Alert severity="warning" sx={{ my: 1 }}>
        <AlertTitle>
          {missing} of {total} prefixes have no site scope
        </AlertTitle>
        PnP devices that connect from an IP address inside one of these prefixes
        are added to the default site{defaultSite}. Assign a site scope to the
        prefixes in NetBox to fix this.
      </Alert>
    );
  }
  if (total > 0) {
    return (
      <Alert severity="success" sx={{ my: 1 }}>
        All {total} prefixes have a site scope
      </Alert>
    );
  }
  return null;
}

function SiteAssignment() {
  const { data, error, isError, isLoading } = useGetSiteAssignmentQuery(
    undefined,
    { refetchOnMountOrArgChange: true },
  );

  if (isError) return <ErrorMessage error={error} />;
  if (isLoading) return <Typography>Loading...</Typography>;

  // prefixes without a site come first, they are the ones to fix
  const rows = [...data.networks].sort(
    (a, b) => Boolean(a.site) - Boolean(b.site),
  );
  const missing = rows.filter((n) => !n.site).length;
  const hasFilter = Object.keys(data.filter).length > 0;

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
      <Typography variant="h6">
        Site assignment of the filtered prefixes
      </Typography>

      {data.errors.map((e) => (
        <Alert key={JSON.stringify(e.filter)} severity="error" sx={{ my: 1 }}>
          <AlertTitle>
            NetBox lookup failed for filter {JSON.stringify(e.filter)}
          </AlertTitle>
          {e.message}
        </Alert>
      ))}
      <Summary data={data} missing={missing} />

      {hasFilter && (
        <>
          <Typography variant="subtitle2" sx={{ mt: 2 }}>
            Site lookup filter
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
            {toYaml([data.filter])}
          </Box>
        </>
      )}

      {rows.length > 0 && (
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Prefix</TableCell>
              <TableCell>Site</TableCell>
              <TableCell>Role</TableCell>
              <TableCell>Description</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((n) => (
              <TableRow
                key={n.prefix}
                sx={n.site ? undefined : { bgcolor: missingRowColor }}
              >
                <TableCell sx={{ fontFamily: "monospace" }}>
                  {n.prefix}
                </TableCell>
                <SiteCell site={n.site} />
                <TableCell>{n.role ?? EMPTY}</TableCell>
                <TableCell>{n.description || EMPTY}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </Box>
  );
}

export default SiteAssignment;
