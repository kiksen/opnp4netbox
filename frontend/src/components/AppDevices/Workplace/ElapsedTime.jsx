import { useState, useEffect } from "react";
import Box from "@mui/material/Box";

function ElapsedTime({ timestamp, sx }) {
  const [elapsed, setElapsed] = useState("");

  useEffect(() => {
    function updateElapsed() {
      // Zeit in Milliseconds
      const now = new Date().getTime();
      const startTime = new Date(timestamp).getTime();
      const diff = Math.floor((now - startTime) / 1000); // Differenz in Sekunden

      if (diff < 60) {
        setElapsed(`${diff} sec ago`);
      } else if (diff < 3600) {
        const minutes = Math.floor(diff / 60);
        const seconds = Math.floor(diff - minutes * 60);
        setElapsed(`${minutes}:${seconds > 9 ? "" : "0"}${seconds} min ago`);
        // setElapsed(`${minutes} min ago`);
      } else if (diff < 86400) {
        const hours = Math.floor(diff / 3600);
        setElapsed(`${hours} h ago`);
      } else {
        const days = Math.floor(diff / 86400);
        setElapsed(`${days} d ago`);
      }
    }

    updateElapsed(); // sofort anzeigen
    const timer = setInterval(updateElapsed, 1000); // jede Sekunde

    return () => clearInterval(timer); // Cleanup
  }, [timestamp]);

  return (
    <Box component="span" sx={sx}>
      {elapsed}
    </Box>
  );
}

export default ElapsedTime;
