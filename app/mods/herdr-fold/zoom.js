// @ts-check
// The preview's zoom without the window: its levels (Fit, then core/media.py's steps), where a picture or a PDF's
// pages stand in the room at a level, the point kept at its middle or under the pointer, the part drawn sharp.
import { MEDIA_LARGEST, MEDIA_ZOOM_MENU, MEDIA_ZOOMS } from "./helper.js";

/** @typedef {{ x: number, y: number }} Point */
/** @typedef {{ width: number, height: number }} Size */
/** @typedef {{ x: number, y: number, width: number, height: number }} Box */
/** Where the content stands: each page's box in it (a picture is one page), each one's scale, its size.
 * @typedef {{ boxes: Box[], scales: number[], size: Size }} Layout */
/** A point of the content by its page: the page and where in it, 0 to 1 across and down. @typedef {{ page: number,
 * fx: number, fy: number }} Anchor */

const STEPS = MEDIA_ZOOMS.map((percent) => percent / 100);
export const MOST = STEPS[STEPS.length - 1];
const NEAR = 1e-3;                 // two levels this close are one (a step reached by the wheel)
const SHARP_ENOUGH = 0.98;         // a picture drawn this sharp of what the screen shows needs no sharper part
export const WHEEL_ZOOM = 0.005;   // the level's change a px of a ⌘ wheel makes (e to it: about 1.2 a mouse's notch)
export const PAN = 40;             // px an arrow key moves a zoomed picture; what a page key keeps in view

/** A wheel's DELTA as it moves a view: SHIFT held, a mouse's wheel turned sideways (a trackpad's, or a wheel that
 * reports across already, as it is). @param {Point} delta @param {boolean} shift @returns {Point} */
export const sideways = (delta, shift) => (shift && !delta.x ? { x: delta.y, y: 0 } : delta);

// code scrolled sideways (a diff's lines, as long as they are): a character's width in the code font by its size, one
// drawn double wide (CJK, emoji) two, a tab four
const ADVANCE = 0.6, DOUBLE = /[\u1100-\u115f\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff\uff00-\uff60\u{1f300}-\u{1faff}]/u;
/** The widest of LINES of code in px at SIZE. @param {string[]} lines @param {number} size */
export const codeWidth = (lines, size) => Math.ceil(lines.reduce((most, line) => Math.max(most, [...line].reduce(
  (sum, char) => sum + (char === "\t" ? 4 : char >= "\u1100" && DOUBLE.test(char) ? 2 : 1), 0)), 0) * size * ADVANCE);
/** Where code WIDE px stands in a ROOM px wide, moved from LEFT by a wheel's BY: from its start to its end.
 * @param {number} left @param {number} by @param {number} wide @param {number} room */
export const codeMoved = (left, by, wide, room) => Math.max(0, Math.min(Math.max(0, wide - room), left - by));

/** LEVEL's words in its field: Fit, else the percent (300%). @param {number | null} level */
export const levelLabel = (level) => (level === null ? "Fit" : `${Math.round(level * 100)}%`);

/** The level + (WAY 1) or − (-1) leads to from LEVEL (null: Fit, which draws at FIT): the next step past it, MOST at
 * most; below the steps over Fit, Fit. @param {number | null} level @param {number} fit @param {1 | -1} way */
export function stepped(level, fit, way) {
  const now = level ?? fit;
  if (way > 0) return STEPS.find((step) => step > now + NEAR) ?? MOST;
  return level === null ? null : [...STEPS].reverse().find((step) => step < now - NEAR && step > fit + NEAR) ?? null;
}

/** LEVEL (null: Fit, at FIT) times FACTOR, as a wheel or a pinch takes it: any level, Fit at the least, MOST at most.
 * @param {number | null} level @param {number} fit @param {number} factor */
export function glided(level, fit, factor) {
  const to = (level ?? fit) * factor;
  return to <= fit + NEAR ? null : Math.min(MOST, to);
}

/** Whether − and + can still go from LEVEL (null: Fit, at FIT): Fit is the least, MOST the most.
 * @param {number | null} level @param {number} fit */
export const zoomEnds = (level, fit) => ({ out: level !== null, in: (level ?? fit) < MOST - NEAR });

/** The level menu's choices: Fit, then 100% to 800% (core's), each with its level, the one at LEVEL on (a level
 * between them: none), Fit's and 100%'s keys. @param {number | null} level */
export const levelChoices = (level) => [null, ...MEDIA_ZOOM_MENU.map((percent) => percent / 100)].map((one) => ({
  level: one, label: levelLabel(one),
  on: one === null ? level === null : level !== null && Math.abs(level - one) < NEAR,
  key: one === null ? "0" : one === 1 ? "1" : null }));

/** A picture of OWN size (its own px) in ROOM at LEVEL, or at Fit (null) as large as ROOM less INSET each side
 * allows and never larger than it is. @param {Size} own @param {number | null} level @param {Size} room
 * @param {number} inset @returns {Layout} */
export function pictureLayout(own, level, room, inset) {
  const scale = level ?? Math.max(1e-3, Math.min(1, (room.width - 2 * inset) / own.width,
    (room.height - 2 * inset) / own.height));
  const size = { width: own.width * scale, height: own.height * scale };
  return { boxes: [{ x: 0, y: 0, ...size }], scales: [scale], size };
}

/** A PDF's pages (SIZES in points) one under another, GAP above each and after the last, at LEVEL, or at Fit (null)
 * each at most its own size and as wide as ROOM less MARGIN each side; the narrower centred. @param {number[][]} sizes
 * @param {number | null} level @param {Size} room @param {number} gap @param {number} margin @returns {Layout} */
export function pdfLayout(sizes, level, room, gap, margin) {
  const scales = sizes.map(([wide]) => level ?? Math.min(1, Math.max(1, room.width - 2 * margin) / wide));
  const width = Math.max(1, ...sizes.map(([wide], n) => wide * scales[n]));
  let top = 0;
  const boxes = sizes.map(([wide, tall], n) => {
    top += gap;
    const box = { x: (width - wide * scales[n]) / 2, y: top, width: wide * scales[n], height: tall * scales[n] };
    top += box.height;
    return box;
  });
  return { boxes, scales, size: { width, height: top + gap } };
}

/** The page at POINT of LAYOUT (the content's px), else the nearest, and where from it (past 0 to 1 beside it: a
 * gap's point stays where it is). @param {Layout} layout @param {Point} point @returns {Anchor} */
export function anchorAt(layout, point) {
  const page = layout.boxes.reduce((best, box, n) => (gapTo(box, point) < gapTo(layout.boxes[best], point) ? n
    : best), 0);
  const box = layout.boxes[page];
  return { page, fx: (point.x - box.x) / box.width, fy: (point.y - box.y) / box.height };
}

/** How far POINT is from BOX up or down (0 inside its height): the page a point beside them is by. @param {Box} box
 * @param {Point} point */
const gapTo = (box, point) => Math.max(0, box.y - point.y, point.y - box.y - box.height);

/** ANCHOR's point in LAYOUT (the content's px). @param {Layout} layout @param {Anchor} anchor @returns {Point} */
export function pointAt(layout, anchor) {
  const box = layout.boxes[Math.min(anchor.page, layout.boxes.length - 1)];
  return { x: box.x + anchor.fx * box.width, y: box.y + anchor.fy * box.height };
}

/** The point of LAYOUT at ROOM's middle for ANCHOR, kept so the content's edge never leaves the room's (an axis the
 * content does not fill: its middle). @param {Layout} layout @param {Size} room @param {Anchor} anchor
 * @returns {Point} */
export function centred(layout, room, anchor) {
  const at = pointAt(layout, anchor), axis = (/** @type {number} */ point, /** @type {number} */ size,
    /** @type {number} */ span) => (size <= span ? size / 2 : Math.min(Math.max(point, span / 2), size - span / 2));
  return { x: axis(at.x, layout.size.width, room.width), y: axis(at.y, layout.size.height, room.height) };
}

/** ANCHOR moved by DELTA (px of the room: a drag's, a wheel's) the other way, as the content follows a hand.
 * @param {Layout} layout @param {Size} room @param {Anchor} anchor @param {Point} delta @returns {Anchor} */
export function panned(layout, room, anchor, delta) {
  const at = centred(layout, room, anchor);
  return anchorAt(layout, centred(layout, room, anchorAt(layout, { x: at.x - delta.x, y: at.y - delta.y })));
}

/** The anchor that keeps the content under AT (a point of the room: the pointer, or its middle) where it is, the
 * layout going from BEFORE to AFTER. @param {Layout} before @param {Layout} after @param {Size} room
 * @param {Anchor} anchor @param {Point} at @returns {Anchor} */
export function zoomedAbout(before, after, room, anchor, at) {
  const middle = centred(before, room, anchor), off = { x: at.x - room.width / 2, y: at.y - room.height / 2 };
  const held = pointAt(after, anchorAt(before, { x: middle.x + off.x, y: middle.y + off.y }));
  return anchorAt(after, centred(after, room, anchorAt(after, { x: held.x - off.x, y: held.y - off.y })));
}

/** Where LAYOUT's boxes stand in ROOM with MIDDLE (centred()'s) at its middle. @param {Layout} layout
 * @param {Size} room @param {Point} middle @returns {Box[]} */
export const placedBoxes = (layout, room, middle) => layout.boxes.map((box) => ({ ...box,
  x: box.x - middle.x + room.width / 2, y: box.y - middle.y + room.height / 2 }));

/** The pages whose boxes (PLACED, placedBoxes()') show in ROOM, by number. @param {Box[]} placed @param {Size} room */
export const pagesShown = (placed, room) => placed.flatMap((box, n) => (box.x < room.width && box.x + box.width > 0
  && box.y < room.height && box.y + box.height > 0 ? [n] : []));

/** The parts of the pages shown (PLACED in ROOM; OWN, MADE: each one's own size and its PNG's px across) to draw at
 * DENSE px a px of the room, whole units outward, LARGEST at most, where the PNG is softer; an image (RASTER) never
 * past its pixels. @returns {{ page: number, part: number[], out: number[] }[]} */
export function sharpParts(layout, placed, room, own, made, dense, raster) {
  return pagesShown(placed, room).flatMap((page) => {
    const box = placed[page], size = own[page], scale = layout.scales[page];
    const wanted = Math.min(scale * dense, raster ? 1 : Infinity);
    if (made[page] / size.width >= wanted * SHARP_ENOUGH) return [];
    const x = Math.max(0, Math.floor(-box.x / scale)), y = Math.max(0, Math.floor(-box.y / scale));
    const w = Math.min(Math.floor(size.width), Math.ceil((room.width - box.x) / scale)) - x;      // whole units
    const h = Math.min(Math.floor(size.height), Math.ceil((room.height - box.y) / scale)) - y;
    const fits = Math.min(wanted, MEDIA_LARGEST / Math.max(w, h));
    return w > 0 && h > 0 ? [{ page, part: [x, y, w, h], out: [Math.max(1, Math.round(w * fits)),
      Math.max(1, Math.round(h * fits))] }] : [];
  });
}

/** Whether the sharp part HAD (sharpParts()' one, made) still serves WANTED: its page, the part inside it, as sharp.
 * @param {{ page: number, part: number[], out: number[] }} had @param {{ page: number, part: number[], out: number[] }}
 * wanted */
export const serves = (had, wanted) => had.page === wanted.page && had.part[0] <= wanted.part[0]
  && had.part[1] <= wanted.part[1] && had.part[0] + had.part[2] >= wanted.part[0] + wanted.part[2]
  && had.part[1] + had.part[3] >= wanted.part[1] + wanted.part[3]
  && had.out[0] / had.part[2] >= (wanted.out[0] / wanted.part[2]) * SHARP_ENOUGH;

/** The scrollbars' thumbs of LAYOUT in ROOM with MIDDLE at its middle, as the app's own (LEAST px long at least): the
 * vertical one's top and length, the horizontal one's left and length; null where the content fits that way.
 * @param {{ size: Size }} layout @param {Size} room @param {Point} middle @param {number} least */
export function thumbs(layout, room, middle, least) {
  const thumb = (/** @type {number} */ size, /** @type {number} */ span, /** @type {number} */ at) => {
    if (size <= span + 0.5) return null;
    const length = Math.max(least, (span * span) / size);
    return { from: ((at - span / 2) / (size - span)) * (span - length), length };
  };
  return { v: thumb(layout.size.height, room.height, middle.y), h: thumb(layout.size.width, room.width, middle.x) };
}

/** The content's move a thumb's (LENGTH long) drag by MOVED px makes, SIZE long in SPAN. @param {number} size
 * @param {number} span @param {number} length @param {number} moved */
export const thumbMoved = (size, span, length, moved) => (span > length ? (moved * (size - span)) / (span - length)
  : 0);

/** Whether LAYOUT is larger than ROOM either way: a drag moves it then. @param {Layout} layout @param {Size} room */
export const overflows = (layout, room) => layout.size.width > room.width + 0.5
  || layout.size.height > room.height + 0.5;
