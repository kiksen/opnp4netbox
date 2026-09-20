/**
 * Copy text to the clipboard. Returns false instead of throwing - the
 * clipboard api needs a secure context (https or localhost) and is simply
 * not there otherwise.
 */
export async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (e) {
    console.error("Could not copy to clipboard:", e);
    return false;
  }
}

/**
 * Offer an in-memory string as a text file download.
 */
export function downloadText(filename, text) {
  const url = URL.createObjectURL(new Blob([text], { type: "text/plain" }));

  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();

  URL.revokeObjectURL(url);
}

/**
 * Make a config name safe to use as a file name.
 */
export function safeFilename(name) {
  const cleaned = (name || "config").replace(/[^\w.-]+/g, "_");
  return `${cleaned}.txt`;
}
