import Box from "@mui/material/Box";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";

import { useGetTrustedCasQuery } from "../../store/slices/apiSlice";
import ErrorMessage from "../Message/ErrorMessage.jsx";
import TrustedCaImport from "./TrustedCaImport.jsx";

function TrustedCas() {
  const { data, error, isError, isLoading } = useGetTrustedCasQuery();

  // the list is Admin only - other roles just don't get the box
  if (isError && error?.status === 403) return null;
  if (isError) return <ErrorMessage error={error} />;
  if (isLoading) return <Typography>Loading...</Typography>;

  return (
    <>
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
        <Typography variant="h6">Trusted SUDI CAs</Typography>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Subject</TableCell>
              <TableCell>Issuer</TableCell>
              <TableCell>Is root</TableCell>
              <TableCell>Valid until</TableCell>
              <TableCell>SHA256 Fingerprint</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {data?.map((ca) => (
              <TableRow key={ca.id}>
                <TableCell>{ca.name}</TableCell>
                <TableCell title={ca.subject}>{ca.subject}</TableCell>
                <TableCell title={ca.issuer}>{ca.issuer}</TableCell>
                {/* a root CA is self-signed */}
                <TableCell>{ca.subject === ca.issuer ? "Yes" : "No"}</TableCell>
                <TableCell>
                  {new Date(ca.not_after).toLocaleDateString()}
                </TableCell>
                <TableCell
                  sx={{ fontFamily: "monospace" }}
                  title={ca.fingerprint_sha256}
                >
                  {ca.fingerprint_sha256.slice(0, 16)}…
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Box>
      <TrustedCaImport />
    </>
  );
}

export default TrustedCas;
