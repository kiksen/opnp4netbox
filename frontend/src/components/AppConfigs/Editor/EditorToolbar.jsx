import ContentCopyIcon from "@mui/icons-material/ContentCopy";
import DeleteForeverIcon from "@mui/icons-material/DeleteForever";
import DownloadIcon from "@mui/icons-material/Download";
import SaveIcon from "@mui/icons-material/Save";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";

const EditorToolbar = ({
  dirty,
  saving,
  onSave,
  onDownload,
  onCopy,
  onDelete,
}) => {
  return (
    <Box sx={{ display: "flex", alignItems: "center", gap: 1, pb: 1 }}>
      <Button
        startIcon={<SaveIcon />}
        loading={saving}
        disabled={!dirty}
        onClick={onSave}
      >
        Save
      </Button>

      <Tooltip title="Download as text file">
        <IconButton size="small" onClick={onDownload}>
          <DownloadIcon fontSize="small" />
        </IconButton>
      </Tooltip>

      <Tooltip title="Copy to clipboard">
        <IconButton size="small" onClick={onCopy}>
          <ContentCopyIcon fontSize="small" />
        </IconButton>
      </Tooltip>

      {dirty ? (
        <Chip size="small" color="warning" label="unsaved changes" />
      ) : null}

      <Box sx={{ flex: 1 }} />

      <Button
        color="error"
        startIcon={<DeleteForeverIcon />}
        onClick={onDelete}
      >
        Delete
      </Button>
    </Box>
  );
};

export default EditorToolbar;
