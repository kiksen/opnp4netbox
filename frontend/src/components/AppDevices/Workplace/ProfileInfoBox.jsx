import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";

import { formatServer } from "./infoBoxStyle";

const ProfileInfoBox = ({ deviceinfo }) => {
  const activeName = deviceinfo?.this_profile;
  const profiles = deviceinfo?.profile_info ?? [];

  return (
    <>
      <Typography variant="h6" sx={{ pt: 2 }}>
        Profile Info:
      </Typography>
      <Paper elevation={3} sx={{ p: 1 }}>
        {profiles.length === 0
          ? "-"
          : profiles.map((p) => (
              <div key={p.profile_name}>
                {p.profile_name}
                {p.profile_name === activeName ? " (active)" : ""}

                <br />
                {p.protocol ? ` ${p.protocol}://${formatServer(p)}` : ""}
                <br />
                {p.created_by ? ` creaded by: ${p.created_by}` : ""}
              </div>
            ))}
      </Paper>
    </>
  );
};

export default ProfileInfoBox;
