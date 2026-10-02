import ContentCopyIcon from "@mui/icons-material/ContentCopy";
import HourglassTopIcon from "@mui/icons-material/HourglassTop";
import LogoutIcon from "@mui/icons-material/Logout";
import RefreshIcon from "@mui/icons-material/Refresh";
import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Card from "@mui/material/Card";
import CardContent from "@mui/material/CardContent";
import Chip from "@mui/material/Chip";
import CircularProgress from "@mui/material/CircularProgress";
import Divider from "@mui/material/Divider";
import Snackbar from "@mui/material/Snackbar";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useState } from "react";

import Logo from "../../assets/logo-responsive.svg?react";
import useLogout from "./useLogout";

const USER_TYPE_LABEL = { local: "Local", entraId: "Entra ID" };

function DetailRow({ label, children }) {
  return (
    <Stack direction="row" spacing={2} alignItems="center">
      <Typography
        variant="body2"
        color="text.secondary"
        sx={{ width: 90, flexShrink: 0 }}
      >
        {label}
      </Typography>
      <Box sx={{ minWidth: 0, overflowWrap: "anywhere" }}>{children}</Box>
    </Stack>
  );
}

// Shown to authenticated users that have no role (NoPermission) yet
function AccessPending({ user, refetch, isFetching }) {
  const logout = useLogout();
  const [copied, setCopied] = useState(false);

  const userType = USER_TYPE_LABEL[user.user_type] ?? user.user_type;

  const handleCopy = async () => {
    const text = [
      "opnp4netbox - access request",
      `Name: ${user.name}`,
      `Username: ${user.preferred_username}`,
      `Sign-in: ${userType}`,
    ].join("\n");
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
    } catch (err) {
      console.error("Copy to clipboard failed:", err);
    }
  };

  return (
    <Box
      sx={{
        height: "100dvh",
        overflowY: "auto",
        display: "flex",
        px: 2,
        py: 2,
      }}
    >
      {/* margin auto centers the content when there is room and lets it
          scroll instead of being clipped when there is not */}
      <Stack spacing={2} alignItems="center" sx={{ m: "auto", width: "100%" }}>
        <Box sx={{ height: "clamp(48px, 18vh, 180px)" }}>
          <Logo style={{ height: "100%", width: "auto" }} />
        </Box>

        <Card
          variant="outlined"
          role="status"
          sx={{ width: "100%", maxWidth: 460, borderRadius: 3 }}
        >
          <CardContent sx={{ p: { xs: 2.5, sm: 3 } }}>
            <Stack spacing={2.5} alignItems="center" textAlign="center">
              <Avatar
                sx={{
                  width: 56,
                  height: 56,
                  bgcolor: "warning.light",
                  color: "warning.contrastText",
                }}
              >
                <HourglassTopIcon fontSize="large" />
              </Avatar>

              <Stack spacing={1}>
                <Typography variant="h5" component="h1" fontWeight={500}>
                  Your account is ready – access pending
                </Typography>
                <Typography color="text.secondary">
                  You signed in successfully, but no permissions have been
                  assigned to your account yet. Ask an administrator to assign
                  you a role.
                </Typography>
              </Stack>

              <Box
                sx={{
                  width: "100%",
                  textAlign: "left",
                  bgcolor: "action.hover",
                  borderRadius: 2,
                  p: 2,
                }}
              >
                <Stack spacing={1.5}>
                  <DetailRow label="Name">
                    <Typography variant="body2">{user.name}</Typography>
                  </DetailRow>
                  <DetailRow label="Username">
                    <Typography variant="body2">
                      {user.preferred_username}
                    </Typography>
                  </DetailRow>
                  <DetailRow label="Sign-in">
                    <Chip label={userType} size="small" variant="outlined" />
                  </DetailRow>
                  <DetailRow label="Role">
                    <Chip
                      label={user.role?.description ?? "No permission"}
                      size="small"
                      color="warning"
                    />
                  </DetailRow>
                </Stack>
              </Box>

              <Stack
                direction={{ xs: "column", sm: "row" }}
                spacing={1.5}
                sx={{ width: "100%" }}
              >
                <Button
                  fullWidth
                  variant="outlined"
                  startIcon={<ContentCopyIcon />}
                  onClick={handleCopy}
                >
                  Copy details
                </Button>
                <Button
                  fullWidth
                  variant="contained"
                  startIcon={
                    isFetching ? (
                      <CircularProgress size={18} color="inherit" />
                    ) : (
                      <RefreshIcon />
                    )
                  }
                  onClick={refetch}
                  disabled={isFetching}
                >
                  Check again
                </Button>
              </Stack>

              <Divider flexItem />

              <Button
                color="inherit"
                startIcon={<LogoutIcon />}
                onClick={logout}
              >
                Sign out / use a different account
              </Button>
            </Stack>
          </CardContent>
        </Card>
      </Stack>

      <Snackbar
        open={copied}
        autoHideDuration={2500}
        onClose={() => setCopied(false)}
        message="Copied to clipboard"
        anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
      />
    </Box>
  );
}

export default AccessPending;
