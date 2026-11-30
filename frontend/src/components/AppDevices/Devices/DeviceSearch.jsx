import ClearIcon from "@mui/icons-material/Clear";
import SearchIcon from "@mui/icons-material/Search";
import IconButton from "@mui/material/IconButton";
import InputAdornment from "@mui/material/InputAdornment";
import TextField from "@mui/material/TextField";

// Search box above the device list, the filtering itself happens in DeviceList
const DeviceSearch = ({ value, onChange }) => {
  const handleKeyDown = (event) => {
    if (event.key === "Escape") onChange("");
  };

  const clearButton = (
    <InputAdornment position="end">
      <IconButton
        size="small"
        aria-label="Clear search"
        onClick={() => onChange("")}
      >
        <ClearIcon fontSize="small" />
      </IconButton>
    </InputAdornment>
  );

  return (
    <TextField
      size="small"
      label="Search"
      value={value}
      onChange={(event) => onChange(event.target.value)}
      onKeyDown={handleKeyDown}
      sx={{ flex: "1 1 240px", minWidth: 240, maxWidth: "50%" }}
      slotProps={{
        input: {
          startAdornment: (
            <InputAdornment position="start">
              <SearchIcon fontSize="small" />
            </InputAdornment>
          ),
          endAdornment: value ? clearButton : null,
        },
      }}
    />
  );
};

export default DeviceSearch;
