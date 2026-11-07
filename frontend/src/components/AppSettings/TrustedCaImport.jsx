import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useState } from "react";

import { useCreateTrustedCasMutation } from "../../store/slices/apiSlice";
import InfoMessage from "../Message/InfoMessage.jsx";

const EXAMPLE = `switch-1234#show platform sudi certificate
-----BEGIN CERTIFICATE-----
MIIDITCCAgmgAwIBAgIJAZozWHjOFsHBMA0GCSqGSIb3DQEBCwUAMC0xDjAMBgNV
BAoTBUNpc2NvMRswGQYDVQQDExJDaXNjbyBSb290IENBIDIwOTkwIBcNMTYwODA5
MjA1ODI4WhgPMjA5OTA4MDkyMDU4MjhaMC
...`;

function TrustedCaImport() {
  const [pem, setPem] = useState("");
  const [name, setName] = useState("");
  const [result, setResult] = useState(null); // { severity, message }
  const [createTrustedCas, { isLoading }] = useCreateTrustedCasMutation();

  const handleImport = async () => {
    try {
      const created = await createTrustedCas({
        pem,
        ...(name.trim() && { name: name.trim() }),
      }).unwrap();
      setResult({
        severity: "success",
        message: `Imported ${created.length} certificate(s): ${created.map((c) => c.name).join(", ")}`,
      });
      setPem("");
      setName("");
    } catch (e) {
      const detail = e?.data?.detail;
      setResult({
        severity: "error",
        message: `${detail?.message ?? detail ?? "Import failed"} (${e?.status})`,
      });
    }
  };

  return (
    <Box
      sx={(theme) => ({
        border: "1px solid",
        borderColor: theme.palette.divider,
        borderRadius: 2,
        m: 2,
        p: 2,
      })}
    >
      <Typography variant="h6">Import trusted CA</Typography>
      <TextField
        multiline
        fullWidth
        minRows={6}
        margin="normal"
        label="PEM certificate(s)"
        placeholder="-----BEGIN CERTIFICATE-----"
        value={pem}
        onChange={(e) => setPem(e.target.value)}
        slotProps={{ input: { sx: { fontFamily: "monospace" } } }}
      />
      <TextField
        size="small"
        label="Name (optional, single certificate only)"
        value={name}
        onChange={(e) => setName(e.target.value)}
        sx={{ minWidth: 320 }}
      />
      <Box sx={{ mt: 1 }}>
        <Button
          variant="contained"
          disabled={!pem.trim() || isLoading}
          onClick={handleImport}
        >
          Import
        </Button>
      </Box>
      <Alert severity="info" sx={{ mt: 2 }}>
        <Typography variant="body2">
          How to get the certificates from a device: run the command below on
          the switch, then copy the output starting at the first -----BEGIN
          CERTIFICATE----- line (up to the last -----END CERTIFICATE-----) into
          the field above. Only CA certificates are accepted; already trusted
          ones are skipped.
        </Typography>
        <Box
          component="pre"
          sx={{
            fontFamily: "monospace",
            bgcolor: "action.hover",
            borderRadius: 1,
            p: 1.5,
            mt: 1,
            mb: 0,
            overflow: "auto",
          }}
        >
          {EXAMPLE}
        </Box>
      </Alert>
      {result && (
        <Box sx={{ mt: 1 }}>
          <InfoMessage severity={result.severity} message={result.message} />
        </Box>
      )}
    </Box>
  );
}

export default TrustedCaImport;
