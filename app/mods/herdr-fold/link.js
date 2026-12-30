// @ts-check
// A link Cmd-clicked in a terminal, which the app hands to this file alone (mod.json's link_handlers, in the layout's
// order): opened as a chat's (links.js); a folder, or what is not there, left to the app's own way.
import { home } from "herdr";
import { linkedFile, openFile, openPage } from "./links.js";

/** @type {import("herdr").HandleLink} */
export async function handleLink({ link, source }) {
  if (link.kind === "url") {
    await openPage(link.url);
    return "handled";
  }
  const folder = source.cwd ?? home(), file = await linkedFile(link.path ?? link.raw, folder, source.machine);
  if (!file) return "pass";
  openFile({ ...file, line: file.line ?? link.line ?? null }, folder, source.machine);
  return "handled";
}
