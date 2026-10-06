import Link from "@mui/material/Link";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";
import { useDispatch, useSelector } from "react-redux";

import { getAuthToken } from "../../auth/authToken.js";
import { apiUrl } from "../../msalConfig.js";
import { useGetSystemLogFilesQuery } from "../../store/slices/apiSlice.jsx";
import { sessionExpired } from "../../store/slices/appSlice.jsx";
import ErrorMessage from "../Message/ErrorMessage.jsx";
function splitDateTime(isoString) {
  const [date, timeFull] = isoString.split("T");
  const time = timeFull.slice(0, 8);
  return { date, time };
}

const DownloadLogs = ({ download_path }) => {
  const token = useSelector((state) => state.app.token);
  const dispatch = useDispatch();
  // read file list via API
  const { data, error, isSuccess } = useGetSystemLogFilesQuery({
    download_path: download_path,
  });

  const handleClick = async (e, filename) => {
    e.preventDefault();

    const download_token = await getAuthToken(token);
    if (!download_token) {
      // no usable session anymore -> back to the login page
      dispatch(sessionExpired());
      return;
    }
    const response = await fetch(
      `${
        apiUrl.api_url
      }info/system/${download_path}/download?filename=${encodeURIComponent(
        filename,
      )}`,
      {
        headers: {
          Authorization: `Bearer ${download_token}`,
        },
      },
    );

    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  // check error, not isError - isError turns false while a refetch is running
  if (error) {
    return <ErrorMessage error={error} />;
  }

  if (data && isSuccess && data.length === 0)
    return (
      <>
        <p>No system logs found</p>
      </>
    );

  if (!data) return <p>Loading...</p>;
  return (
    <>
      <Table aria-labelledby="tableTitle" stickyHeader>
        <TableHead>
          <TableRow>
            <TableCell>Created</TableCell>
            <TableCell>Modified</TableCell>
            <TableCell>Filename</TableCell>
          </TableRow>
        </TableHead>

        <TableBody>
          {data.map((item) => (
            <TableRow key={item.id}>
              <TableCell align="left">
                <Typography>{splitDateTime(item.cdatetime).date}</Typography>
                <Typography>{splitDateTime(item.cdatetime).time}</Typography>
              </TableCell>
              <TableCell align="left">
                <Typography>{splitDateTime(item.mdatetime).date}</Typography>
                <Typography>{splitDateTime(item.mdatetime).time}</Typography>
              </TableCell>
              <TableCell align="left">
                <Link
                  href="#"
                  onClick={(e) => handleClick(e, item.filename)}
                  underline="hover"
                >
                  {item.filename}
                </Link>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </>
  );
};

export default DownloadLogs;
