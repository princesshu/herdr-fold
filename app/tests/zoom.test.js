// @ts-check
// Tests for the preview's zoom (zoom.js): its levels and their ends, where a picture or a PDF's pages stand in the
// room, the point kept under the pointer or at the middle, a pan stopped at the edges, the part drawn sharp.
import test from "node:test";
import assert from "node:assert/strict";
import { anchorAt, centred, codeMoved, codeWidth, glided, levelChoices, levelLabel, MOST, overflows,
  pagesShown, panned, pdfLayout, pictureLayout, placedBoxes, pointAt, serves, sharpParts, sideways, stepped,
  thumbMoved, thumbs, zoomedAbout, zoomEnds } from "../mods/herdr-fold/zoom.js";

const ROOM = { width: 800, height: 600 };
const MIDDLE = { page: 0, fx: 0.5, fy: 0.5 };
/** X rounded to a hundredth, as a place is compared. @param {number} x */
const near = (x) => Math.round(x * 100) / 100;

test("+ and − step 25 · 50 · 75 · 100 · 150 · 200 · 300 · 400 · 600 · 800, never under Fit nor past 800%", () => {
  assert.equal(stepped(null, 0.4, 1), 0.5);                  // from Fit at 40%: the next step past it
  assert.equal(stepped(null, 1, 1), 1.5);                    // a small picture's Fit is 100%
  assert.equal(stepped(1.5, 0.4, 1), 2);
  assert.equal(stepped(2.4, 0.4, 1), 3);                     // a wheel's level: the next step past it
  assert.equal(stepped(8, 0.4, 1), MOST);
  assert.equal(stepped(3, 0.4, -1), 2);
  assert.equal(stepped(0.5, 0.4, -1), null);                 // 25% is under Fit's 40%: Fit
  assert.equal(stepped(null, 0.4, -1), null);
  assert.deepEqual(zoomEnds(null, 0.4), { out: false, in: true });     // − dim at Fit
  assert.deepEqual(zoomEnds(8, 0.4), { out: true, in: false });        // + dim at 800%
});

test("the wheel and the pinch reach any level between Fit and 800%", () => {
  assert.equal(near(/** @type {number} */ (glided(1, 0.4, 1.1))), 1.1);
  assert.equal(glided(0.45, 0.4, 0.8), null);                // under Fit: Fit
  assert.equal(glided(7, 0.4, 2), MOST);
  assert.equal(near(/** @type {number} */ (glided(null, 0.4, 1.5))), 0.6);
});

test("the field says Fit or the percent; the menu checks only a level it lists, and keys Fit and 100%", () => {
  assert.deepEqual([levelLabel(null), levelLabel(3), levelLabel(1.234)], ["Fit", "300%", "123%"]);
  assert.deepEqual(levelChoices(4).map(({ label, on, key }) => [label, on, key]), [["Fit", false, "0"],
    ["100%", false, "1"], ["200%", false, null], ["400%", true, null], ["800%", false, null]]);
  assert.equal(levelChoices(3).some((one) => one.on), false);       // 300% (the wheel's): no check
  assert.equal(levelChoices(null)[0].on, true);
});

test("a picture at Fit is as large as the room allows, never larger than it is, centred", () => {
  const big = pictureLayout({ width: 1600, height: 900 }, null, ROOM, 24);
  assert.equal(near(big.scales[0]), 0.47);                   // (800 - 48) / 1600
  const small = pictureLayout({ width: 200, height: 100 }, null, ROOM, 24);
  assert.equal(small.scales[0], 1);
  const [box] = placedBoxes(small, ROOM, centred(small, ROOM, MIDDLE));
  assert.deepEqual(box, { x: 300, y: 250, width: 200, height: 100 });
  assert.equal(overflows(small, ROOM), false);
  assert.equal(overflows(pictureLayout({ width: 200, height: 100 }, 8, ROOM, 24), ROOM), true);
});

test("a pan stops at the picture's edge; an axis it does not fill stays centred", () => {
  const wide = pictureLayout({ width: 400, height: 100 }, 4, ROOM, 24);       // 1600 x 400 in an 800 x 600 room
  const left = panned(wide, ROOM, MIDDLE, { x: 5000, y: 300 });            // dragged far right and down
  assert.deepEqual(centred(wide, ROOM, left), { x: 400, y: 200 });         // its left edge at the room's, y centred
  const right = panned(wide, ROOM, MIDDLE, { x: -5000, y: 0 });
  assert.deepEqual(placedBoxes(wide, ROOM, centred(wide, ROOM, right))[0].x, -800);   // its right edge at the room's
  const moved = panned(wide, ROOM, MIDDLE, { x: -100, y: 0 });
  assert.equal(centred(wide, ROOM, moved).x, 900);           // the content follows the hand: 100 px to the left
});

test("the point under the pointer stays there as the level changes; + and − keep the middle", () => {
  const own = { width: 1000, height: 1000 };
  const before = pictureLayout(own, 1, ROOM, 24), after = pictureLayout(own, 2, ROOM, 24);
  const at = { x: 600, y: 200 };
  const under = (/** @type {any} */ layout, /** @type {any} */ anchor) => {
    const middle = centred(layout, ROOM, anchor);
    return { x: middle.x + at.x - 400, y: middle.y + at.y - 300 };
  };
  const was = under(before, MIDDLE), anchor = zoomedAbout(before, after, ROOM, MIDDLE, at);
  const now = under(after, anchor);
  assert.deepEqual({ x: near(now.x / 2), y: near(now.y / 2) }, { x: near(was.x), y: near(was.y) });
  const kept = zoomedAbout(before, after, ROOM, MIDDLE, { x: 400, y: 300 });
  assert.deepEqual(centred(after, ROOM, kept), { x: 1000, y: 1000 });
});

test("a PDF's pages one under another a gap apart, at Fit each at most its own size, at a level all at one", () => {
  const sizes = [[612, 792], [792, 612]];
  const fit = pdfLayout(sizes, null, ROOM, 16, 32);
  assert.deepEqual(fit.scales.map(near), [1, near(736 / 792)]);           // the turned one narrower to fit
  assert.equal(fit.boxes[0].y, 16);
  assert.equal(fit.boxes[1].y, 16 + 792 + 16);
  assert.equal(fit.boxes[0].x, (736 - 612) / 2);                          // centred on the widest
  const level = pdfLayout(sizes, 2, ROOM, 16, 32);
  assert.deepEqual(level.scales, [2, 2]);
  assert.equal(level.size.width, 1584);
  assert.equal(level.size.height, 16 + 1584 + 16 + 1224 + 16);
});

test("a PDF opens at its top and its anchor keeps the page and the place in it across a resize", () => {
  const sizes = [[612, 792], [612, 792], [612, 792]];
  const top = { page: 0, fx: 0.5, fy: 0 };
  const layout = pdfLayout(sizes, null, ROOM, 16, 32);
  assert.equal(centred(layout, ROOM, top).y, 300);            // the document's top at the room's
  const second = anchorAt(layout, { x: 400, y: 16 + 792 + 16 + 396 });
  assert.deepEqual(second, { page: 1, fx: (400 - layout.boxes[1].x) / 612, fy: 0.5 });
  const narrow = pdfLayout(sizes, null, { width: 400, height: 600 }, 16, 32);
  assert.equal(near(pointAt(narrow, second).y - narrow.boxes[1].y), near(narrow.boxes[1].height / 2));
});

test("a wheel's small steps pass the gap between two pages", () => {
  const layout = pdfLayout([[612, 792], [612, 792]], null, ROOM, 16, 32);
  let anchor = { page: 0, fx: 0.5, fy: 0 };
  for (let n = 0; n < 200; n++) anchor = panned(layout, ROOM, anchor, { x: 0, y: -5 });
  assert.equal(near(centred(layout, ROOM, anchor).y), 300 + 1000);
});

test("only a page in view is drawn sharp, and only what shows of it, past what the PNG made has", () => {
  const sizes = [[612, 792], [612, 792]];
  const room = { width: 400, height: 300 }, layout = pdfLayout(sizes, 4, room, 16, 32);
  const middle = centred(layout, room, { page: 0, fx: 0.5, fy: 0.5 }), placed = placedBoxes(layout, room, middle);
  assert.deepEqual(pagesShown(placed, room), [0]);
  const [part] = sharpParts(layout, placed, room, sizes.map(([width, height]) => ({ width, height })), [1600, 1600],
    2, false);
  assert.equal(part.page, 0);
  assert.deepEqual(part.part, [256, 358, 100, 76]);            // 400 x 300 px at 4: 100 x 75 points, outward
  assert.deepEqual(part.out, [800, 608]);                      // twice the room's px: a Mac's screen
  const fitted = pdfLayout(sizes, null, room, 16, 32);
  assert.deepEqual(sharpParts(fitted, placedBoxes(fitted, room, centred(fitted, room, { page: 0, fx: 0.5, fy: 0 })),
    room, sizes.map(([width, height]) => ({ width, height })), [1600, 1600], 2, false), []);   // Fit: sharp as made
});

test("an image is never drawn past its own pixels, and LARGEST bounds a part", () => {
  const own = { width: 4000, height: 3000 }, layout = pictureLayout(own, 2, ROOM, 24);
  const placed = placedBoxes(layout, ROOM, centred(layout, ROOM, MIDDLE));
  const [part] = sharpParts(layout, placed, ROOM, [own], [1600], 2, true);
  assert.deepEqual(part.out, [part.part[2], part.part[3]]);    // its own pixels, not four times them
  assert.deepEqual(sharpParts(layout, placed, ROOM, [own], [4000], 2, true), []);     // the original already
  const vector = pictureLayout({ width: 300, height: 200 }, 8, ROOM, 24);
  const [svg] = sharpParts(vector, placedBoxes(vector, ROOM, centred(vector, ROOM, MIDDLE)), ROOM,
    [{ width: 300, height: 200 }], [600], 4, false);
  assert.ok(Math.max(...svg.out) <= 8192);
});

test("a part made still serves while what shows is inside it, as sharp", () => {
  const had = { page: 0, part: [100, 100, 200, 200], out: [800, 800] };
  assert.equal(serves(had, { page: 0, part: [120, 110, 150, 150], out: [600, 600] }), true);
  assert.equal(serves(had, { page: 1, part: [120, 110, 150, 150], out: [600, 600] }), false);
  assert.equal(serves(had, { page: 0, part: [50, 110, 150, 150], out: [600, 600] }), false);
  assert.equal(serves(had, { page: 0, part: [120, 110, 150, 150], out: [1200, 1200] }), false);    // zoomed further
});

test("Shift turns a mouse's wheel sideways; a wheel or a trackpad that tells across already is as it is", () => {
  assert.deepEqual(sideways({ x: 0, y: -40 }, true), { x: -40, y: 0 });
  assert.deepEqual(sideways({ x: 0, y: -40 }, false), { x: 0, y: -40 });
  assert.deepEqual(sideways({ x: -40, y: 0 }, true), { x: -40, y: 0 });    // macOS turned it already
  assert.deepEqual(sideways({ x: 12, y: -7 }, true), { x: 12, y: -7 });
});

test("the thumbs show where the room is in the content, and a thumb's drag moves it as far", () => {
  const layout = pictureLayout({ width: 400, height: 300 }, 4, ROOM, 24);    // 1600 x 1200
  const { v, h } = thumbs(layout, ROOM, { x: 800, y: 600 }, 24);
  assert.deepEqual(v, { from: 150, length: 300 });
  assert.deepEqual(h, { from: 200, length: 400 });
  assert.equal(thumbs(pictureLayout({ width: 400, height: 300 }, null, ROOM, 24), ROOM, { x: 0, y: 0 }, 24).v, null);
  assert.equal(thumbMoved(1200, 600, 300, 30), 60);
});

test("a diff's code moves sideways from its lines' start to the longest one's end, and no further", () => {
  const wide = codeWidth(["const page = 20;", "\treturn books;", "語 = 1"], 12);
  assert.equal(wide, Math.ceil(17 * 12 * 0.6));                 // the tab four, so the second is the longest
  assert.equal(codeWidth(["語語語"], 10), 36);                    // drawn double wide
  assert.equal(codeWidth([], 12), 0);
  assert.equal(codeMoved(0, -30, 200, 120), 30);                // a wheel to the left shows what is on the right
  assert.equal(codeMoved(70, -30, 200, 120), 80);
  assert.equal(codeMoved(10, 30, 200, 120), 0);
  assert.equal(codeMoved(0, -30, 100, 120), 0);                 // it fits: nothing moves
});
