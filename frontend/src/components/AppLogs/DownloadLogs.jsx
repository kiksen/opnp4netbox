import { InteractionRequiredAuthError } from "@azure/msal-browser";
import Link from "@mui/material/Link";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";
import { useSelector } from "react-redux";

import { apiUrl, loginRequest } from "../../msalConfig.js";
import { msalInstance } from "../../msalInstance.js";
import { useGetSystemLogFilesQuery } from "../../store/slices/apiSlice.jsx";
import ErrorMessage from "../Message/ErrorMessage.jsx";
function splitDateTime(isoString) {
  const [date, timeFull] = isoString.split("T");
  const time = timeFull.slice(0, 8);
  return { date, time };
}

const DownloadLogs = ({ download_path }) => {
  const token = useSelector((state) => state.app.token);
  // read file list via API
  const { data, error, isSuccess } = useGetSystemLogFilesQuery({
    download_path: download_path,
  });

  const handleClick = async (e, filename) => {
    e.preventDefault();

    let download_token = null;

    if (token) {
      // found local user token
      download_token = token;
    } else {
      // find entra access token
      const accounts = msalInstance.getAllAccounts();
      if (accounts.length > 0) {
        try {
          const result = await msalInstance.acquireTokenSilent({
            account: accounts[0],
            ...loginRequest,
          });
          download_token = result.accessToken;
        } catch (err) {
          if (err instanceof InteractionRequiredAuthError) {
            msalInstance.acquireTokenRedirect(loginRequest);
            return;
          }
          throw err;
        }
      }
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
