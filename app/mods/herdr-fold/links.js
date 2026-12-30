// @ts-check
// What a link opens, wherever one is pressed: a page in the browser (core/media.py's: Chrome, else the Mac's default
// one), a file in the space's preview tab or an editor tab, at its line (core/named_files.py finds it).
import { TextView } from "gpui-base";
import { home, notify } from "herdr";
import { MEDIA, NAMED_FILES } from "./helper.js";
import { said, safeMarkdown, unpictured } from "./logic.js";
import { showPreview } from "./preview.js";
import { python } from "./python.js";
import { previewOf } from "./report.js";

/** @param {string} title @param {unknown} e */
const failed = (title, e) => void notify({ title, body: said(e), level: "error" });

/** The web page at URL, in the browser. @param {string} url */
export async function openPage(url) {
  try {
    if (!(await python(MEDIA, ["open", url], home(), null)).opened) throw new Error("No browser to open it in");
  } catch (e) {
    failed("The page was not opened", e);
  }
}

/** The file that is there by a link's ADDRESS, its line with it, looked for from FOLDER on machine ON; else null.
 * @param {string} address @param {string} folder @param {string | null} on
 * @returns {Promise<{ path: string, line: number | null } | null>} */
export const linkedFile = async (address, folder, on) =>
  (await python(NAMED_FILES, ["--link", folder, address], folder, on)).file;

/** FILE (linkedFile's) in the preview or an editor tab. @param {{ path: string, line: number | null }} file
 * @param {string} folder @param {string | null} on */
export const openFile = (file, folder, on) => showPreview({ kind: "file", ...previewOf(file.path, folder), on,
  ...(file.line ? { line: file.line } : {}) });

/** ADDRESS, a link's in words read from FOLDER on machine ON (null: words of no folder, an issue's).
 * @param {string} address @param {string | null} folder @param {string | null} on */
async function openLink(address, folder, on) {
  if (/^https?:\/\//i.test(address)) return openPage(address);
  try {
    if (!folder) throw new Error("It is no web page");
    const file = await linkedFile(address, folder, on);
    if (!file) throw new Error("The file it names is not there");
    openFile(file, folder, on);
  } catch (e) {
    failed("The link was not opened", e);
  }
}

/** An agent's MARKDOWN drawn: its links open from FOLDER on this Mac, no image is fetched, HTML is text.
 * @param {string} id @param {string} markdown @param {string} folder */
export const agentText = (id, markdown, folder) => TextView.markdown(id, unpictured(markdown)).raw_html(false)
  .on_link_click((url) => void openLink(url, folder, null));

/** MARKDOWN anyone may have written (an issue's, a review's, a file's in FOLDER on machine ON) drawn, to select from:
 * safe (no image fetched, HTML is text). @param {string} id @param {string} markdown @param {string | null} [folder]
 * @param {string | null} [on] */
export const anyonesText = (id, markdown, folder = null, on = null) => TextView.markdown(id, safeMarkdown(markdown))
  .selectable().on_link_click((url) => void openLink(url, folder, on));
