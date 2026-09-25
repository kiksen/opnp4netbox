import CachedIcon from "@mui/icons-material/Cached";
import ContentCopyIcon from "@mui/icons-material/ContentCopy";
import DownloadIcon from "@mui/icons-material/Download";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import FormControl from "@mui/material/FormControl";
import IconButton from "@mui/material/IconButton";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Select from "@mui/material/Select";
import { useTheme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useEffect, useState } from "react";
import { useSelector } from "react-redux";

import { useGetExecResultsQuery } from "../../../store/slices/apiSlice";
import ErrorMessage from "../../Message/ErrorMessage";

function dateMaker(datetime) {
  const date = new Date(datetime.replace(/(\.\d{3})\d+/, "$1")); // Kürzt Mikrosekunden auf Millisekunden, behält Zeitzonen-Suffix

  const datePart = date.toLocaleDateString("de-DE", {
    day: "2-digit",
    month: "2-digit",
  });
  const timePart = date.toLocaleTimeString("de-DE", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });

  return `${datePart} ${timePart}`;
}

const Outputview = () => {
  const theme = useTheme();

  const deviceObj = useSelector((state) => state.app.selected_device_obj);

  const { isError, isLoading, isFetching, data, error, refetch } =
    useGetExecResultsQuery(deviceObj?.id, {
      skip: !deviceObj,
    });

  // id of the exec result which is shown in the paper below the dropdown
  const [selectedId, setSelectedId] = useState("");

  // reset the selection when another device is picked in the device list
  useEffect(() => {
    setSelectedId("");
  }, [deviceObj?.id]);

  // preselect the newest result - and keep the select in a valid range
  useEffect(() => {
    if (!data || data.length === 0) {
      setSelectedId("");
      return;
    }
    setSelectedId((current) =>
      data.some((entry) => entry.id === current) ? current : data[0].id,
    );
  }, [data]);

  if (!deviceObj)
    return (
      <>
        <Box
          variant="outlined"
          sx={{
            border: "1px solid",
            borderColor: theme.palette.divider,
            borderRadius: 2,
            mt: 2,
            p: 2,
          }}
        >
          <Typography>No device selected!</Typography>
        </Box>
      </>
    );

  if (isError) {
    return <ErrorMessage error={error} />;
  }

  const selected = data?.find((entry) => entry.id === selectedId);

  const outputText = selected ? selected.received_text.join("\n") : "";

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(outputText);
    } catch (e) {
      // clipboard api is not available without a secure context (https)
      console.error("Could not copy output to clipboard:", e);
    }
  };

  const handleDownload = () => {
    const filename = `${deviceObj.hostname}_${selected.exec_send.replace(
      /\s+/g,
      "_",
    )}_${selected.id}.txt`;

    const url = URL.createObjectURL(
      new Blob([outputText], { type: "text/plain" }),
    );

    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.click();

    URL.revokeObjectURL(url);
  };

  return (
    <Box
      variant="outlined"
      sx={{
        border: "1px solid",
        borderColor: theme.palette.divider,
        borderRadius: 2,
        mt: 2,
        mb: 2,
        p: 2,
        // füllt die Höhe des Tab-Panels - das Paper unten nimmt den Rest
        display: "flex",
        flexDirection: "column",
        flex: 1,
        minHeight: 0,
      }}
    >
      <Typography variant="h6" sx={{ pt: 0 }}>
        Device output:
      </Typography>

      <Box sx={{ pt: 1, pb: 2, display: "flex", justifyContent: "left" }}>
        <Button
          startIcon={<CachedIcon />}
          loading={isFetching}
          onClick={() => refetch()}
        >
          Refresh output
        </Button>
      </Box>

      <FormControl fullWidth sx={{ mb: 2 }} disabled={!data?.length}>
        <InputLabel id="exec-result-select-label">Output</InputLabel>
        <Select
          labelId="exec-result-select-label"
          id="exec-result-select"
          value={selectedId}
          label="Output"
          onChange={({ target }) => setSelectedId(target.value)}
        >
          {(data ?? []).map((entry) => (
            <MenuItem key={entry.id} value={entry.id}>
              {`${dateMaker(entry.timestamp)} – ${entry.exec_send}`}
            </MenuItem>
          ))}
        </Select>
      </FormControl>

      {selected ? (
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <Typography
            variant="body2"
            sx={{ color: "primary.main", fontWeight: 300 }}
          >
            {selected.exec_send} – {dateMaker(selected.timestamp)}
          </Typography>
          <Box>
            <Tooltip title="Copy to clipboard">
              <IconButton size="small" onClick={handleCopy}>
                <ContentCopyIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <Tooltip title="Download as text file">
              <IconButton size="small" onClick={handleDownload}>
                <DownloadIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>
        </Box>
      ) : null}

      <Paper
        elevation={3}
        sx={{
          p: 2,
          mt: 1,
          overflow: "auto",
          flex: 1,
          minHeight: 0,
          fontFamily: "monospace",
          fontSize: "0.875rem",
          whiteSpace: "pre",
        }}
      >
        {selected
          ? selected.received_text.map((line, index) => (
              <Box component="div" key={index}>
                {line || " "}
              </Box>
            ))
          : isLoading
            ? "Loading..."
            : "No output yet!"}
      </Paper>
    </Box>
  );
};

export default Outputview;
