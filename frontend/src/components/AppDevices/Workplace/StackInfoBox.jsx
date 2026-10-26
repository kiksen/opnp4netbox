import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";

const StackInfoBox = ({ deviceinfo }) => {
  const stackInfo = deviceinfo?.stack_info;
  const members = stackInfo?.stack ?? [];

  return (
    <>
      <Typography variant="h6" sx={{ pt: 2 }}>
        Stack Info:
      </Typography>
      <Paper elevation={3} sx={{ p: 1 }}>
        {members.length > 1
          ? members.map((m) => (
              <div key={m.udi || m.slot}>
                Slot {m.slot} - {m.role} - {m.model_type} - {m.serial} - prio{" "}
                {m.priority} - {m.mac_address} - {m.mode}
              </div>
            ))
          : "Standalone"}
      </Paper>
    </>
  );
};

export default StackInfoBox;
