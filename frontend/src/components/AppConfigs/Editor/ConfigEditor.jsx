import { EditorView } from "@codemirror/view";
import Box from "@mui/material/Box";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import CodeMirror from "@uiw/react-codemirror";
import { useEffect, useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import {
  useDeleteConfigMutation,
  useGetConfigQuery,
  useUpdateConfigMutation,
} from "../../../store/slices/apiSlice";
import { setConfigDirty, setConfigObj } from "../../../store/slices/appSlice";
import ErrorMessage from "../../Message/ErrorMessage";
import InfoMessage from "../../Message/InfoMessage";
import MutationSnackbar from "../../MutationSnackbar/MutationSnackbar";
import { cisco } from "./ciscoLanguage";
import DeleteConfigDialog from "./DeleteConfigDialog";
import EditorToolbar from "./EditorToolbar";
import { copyText, downloadText, safeFilename } from "./fileActions";

const EMPTY_DRAFT = {
  name: "",
  description: "",
  content: "",
  is_default: false,
};

const ConfigEditor = () => {
  const dispatch = useDispatch();

  const configObj = useSelector((state) => state.app.selected_config_obj);

  const {
    data: server,
    error,
    isError,
    isLoading,
  } = useGetConfigQuery(configObj?.id, { skip: !configObj });

  const [updateConfig, result_updateConfig] = useUpdateConfigMutation();
  const [deleteConfig, result_deleteConfig] = useDeleteConfigMutation();

  const [draft, setDraft] = useState(EMPTY_DRAFT);
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const [showSnackbar, setShowSnackbar] = useState(false);
  const [copyFailed, setCopyFailed] = useState(false);

  /*
    The RTK Query cache entry IS the baseline for the dirty check. The draft is
    re-seeded whenever another config is opened or the server version changes -
    so after a successful save the "Config" tag invalidation refetches, updated
    changes, the draft is reset and dirty falls back to false on its own.
    No manual "saved" flag that could drift.
  */
  useEffect(() => {
    if (!server) {
      setDraft(EMPTY_DRAFT);
      return;
    }
    setDraft({
      name: server.name,
      description: server.description ?? "",
      content: server.content ?? "",
      is_default: server.is_default ?? false,
    });
  }, [server?.id, server?.updated]);

  /*
    "dirty" = the editor holds unsaved changes, i.e. the draft differs from the
    stored version. It is derived on every render instead of being stored, so it
    cannot drift out of sync. It drives three things: the Save button and the
    "unsaved changes" chip, the discard dialog in the config list (over
    config_is_dirty in redux) and the beforeunload prompt below.

    This comparison is also why content travels as a plain str and not as a
    list[str] like ExecResult.received_text does: splitlines()/join() would drop
    a trailing newline, so the saved config would come back different from what
    was sent and dirty would stay true forever. For the same reason the backend
    normalizes CRLF to LF on write (crud/config_file.py).
  */
  const dirty =
    !!server &&
    (draft.name !== server.name ||
      draft.description !== (server.description ?? "") ||
      draft.content !== (server.content ?? ""));

  useEffect(() => {
    dispatch(setConfigDirty(dirty));
  }, [dirty]);

  // reset the dirty flag when the editor goes away
  useEffect(() => {
    return () => {
      dispatch(setConfigDirty(false));
    };
  }, []);

  // native "leave site?" prompt while there are unsaved changes
  useEffect(() => {
    if (!dirty) return;

    const handler = (event) => {
      event.preventDefault();
      event.returnValue = "";
    };

    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [dirty]);

  useEffect(() => {
    if (
      result_updateConfig.isSuccess ||
      result_updateConfig.isError ||
      result_deleteConfig.isSuccess ||
      result_deleteConfig.isError
    ) {
      setShowSnackbar(true);
    }
  }, [
    result_updateConfig.isSuccess,
    result_updateConfig.isError,
    result_deleteConfig.isSuccess,
    result_deleteConfig.isError,
  ]);

  if (!configObj) {
    return <InfoMessage message="No config selected!" severity="info" />;
  }

  if (isError) {
    return <ErrorMessage error={error} />;
  }

  if (isLoading) {
    return <Typography>Loading...</Typography>;
  }

  const handleSave = () => {
    updateConfig({
      id: server.id,
      name: draft.name,
      description: draft.description || null,
      content: draft.content,
      is_default: draft.is_default,
    });
  };

  // download and copy work on the draft - what you see is what you get,
  // even when it is not saved yet
  const handleDownload = () => {
    downloadText(safeFilename(draft.name), draft.content);
  };

  const handleCopy = async () => {
    const ok = await copyText(draft.content);
    setCopyFailed(!ok);
    if (!ok) setShowSnackbar(true);
  };

  const handleDelete = () => {
    setShowDeleteDialog(false);
    deleteConfig({ id: server.id });
    dispatch(setConfigDirty(false));
    dispatch(setConfigObj(null));
  };

  const handleSnackbarClose = () => {
    setShowSnackbar(false);
    setCopyFailed(false);
    result_updateConfig.reset();
    result_deleteConfig.reset();
  };

  const active_result = result_deleteConfig.isUninitialized
    ? result_updateConfig
    : result_deleteConfig;

  return (
    <>
      <EditorToolbar
        dirty={dirty}
        saving={result_updateConfig.isLoading}
        onSave={handleSave}
        onDownload={handleDownload}
        onCopy={handleCopy}
        onDelete={() => setShowDeleteDialog(true)}
      />

      <Box sx={{ display: "flex", gap: 2, pb: 1 }}>
        <TextField
          size="small"
          label="Name"
          value={draft.name}
          slotProps={{ htmlInput: { maxLength: 75 } }}
          onChange={(event) =>
            setDraft((d) => ({ ...d, name: event.target.value }))
          }
        />
        <TextField
          size="small"
          label="Description"
          fullWidth
          value={draft.description}
          slotProps={{ htmlInput: { maxLength: 255 } }}
          onChange={(event) =>
            setDraft((d) => ({ ...d, description: event.target.value }))
          }
        />
      </Box>

      <Box sx={{ flex: 1, minHeight: 0, overflow: "auto" }}>
        <CodeMirror
          value={draft.content}
          height="100%"
          extensions={[cisco(), EditorView.lineWrapping]}
          basicSetup={{
            lineNumbers: true,
            foldGutter: false,
            highlightActiveLine: true,
          }}
          onChange={(value) => setDraft((d) => ({ ...d, content: value }))}
        />
      </Box>

      <DeleteConfigDialog
        open={showDeleteDialog}
        name={server?.name}
        onCancel={() => setShowDeleteDialog(false)}
        onConfirm={handleDelete}
      />

      {copyFailed ? (
        <MutationSnackbar
          open={showSnackbar}
          mutation_result={{ isError: true }}
          success_message=""
          error_message="Could not copy - the clipboard needs https or localhost."
          severity="warning"
          onClose={handleSnackbarClose}
        />
      ) : (
        <MutationSnackbar
          open={showSnackbar}
          mutation_result={active_result}
          success_message={
            active_result?.data?.detail?.message ?? "Config saved!"
          }
          error_message={
            active_result?.error?.data?.detail?.message ?? "Unknown error!"
          }
          severity={active_result.isError ? "error" : "success"}
          onClose={handleSnackbarClose}
        />
      )}
    </>
  );
};

export default ConfigEditor;
