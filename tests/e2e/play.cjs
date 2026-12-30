/* Uses Cortexa through its real interface and stops at the first thing that does not work.
 *
 *   node tests/e2e/play.cjs <address with key> [part]
 *
 * Parts can run side by side against one server: explore, clocks, build, industry, proving, kinds, operating, fly, journey, film, return, docking, ship, drive, pads, programmes, plan, workshop, works, settings, limits, search, gaps, parts, evidence, wind, fleet, fit, booster, service, growth, laboratory, mind, invent, talk, expedition, kept, limits.
 * One part by itself: memory (it opens the window anew and looks for what was open before).
 */
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

const url = process.argv[2];
const only = process.argv[3];
const shots = process.env.SHOTS;
const mark = Date.now().toString(36).slice(-5); // so that the same server can be played on twice

/** Choose in a list by the beginning of what it says. */
async function choose(within, label, says) {
  const list = within.locator("label.field").filter({ hasText: new RegExp(`^${label}`) }).locator("select").first();
  await list.waitFor({ timeout: 15000 });
  const value = await list.evaluate((e, [src, flags]) => [...e.options].find((o) => new RegExp(src, flags).test(o.textContent.trim()))?.value, [says.source, says.flags]);
  assert.ok(value !== undefined, `${label}: nothing like ${says}`);
  await list.selectOption(value);
}

/** The full test of something completed. The same version is not tested twice: on a server that was played on before, the answer is there already. */
async function full(p, timeout) {
  const go = p.getByRole("button", { name: "Test it in full" });
  if (await go.count()) await go.click();
  await p.getByRole("button", { name: "Tested in full" }).waitFor({ timeout });
}

/** Fly what stands in the form. If the pad, the booster or the ship is not free yet, the days pass first. */
async function fly(p) {
  const go = p.locator(".panel").getByRole("button", { name: "Fly it", exact: true });
  for (let i = 0; i < 25; i++) {
    await go.waitFor({ timeout: 20000 });
    await p.waitForTimeout(700);
    const on = p.locator(".stands-in-the-way button").first();
    if (await on.count()) { await on.click({ timeout: 15000 }).catch(() => {}); continue; } // parts that run side by side share the pads and the days
    if (!(await go.isEnabled())) continue;
    await go.click({ timeout: 15000 }).catch(() => {});
    if (await p.getByRole("button", { name: "Calculating the flight" }).waitFor({ timeout: 6000 }).then(() => true, () => false)) return;
  }
  throw new Error("the flight could not begin");
}

const parts = {
  /** What the owner did is there again: the claim is named at its place, and the page that was open opens again (D-132). */
  async memory({ p, say }) {
    const claimed = await p.evaluate(async () => (await (await fetch("/api/holdings")).json()).places.find((s) => s.name === "Test pad"));
    assert.ok(claimed, "there is a pad of one's own");
    await p.evaluate(() => cortexa.game().set({ selection: { type: "ground", body: "earth", lat: 28.6086, lon: -80.6039, height: 0 } }));
    await p.locator(".yours button").filter({ hasText: "Test pad" }).waitFor({ timeout: 15000 });
    assert.equal(await p.getByRole("button", { name: "Claim this place", exact: true }).count(), 0, "it offers to claim what is claimed already");
    if (shots) await p.screenshot({ path: `${shots}/memory-ground.png` });
    await p.getByRole("button", { name: "Open your site" }).click();
    await p.locator(".card .over").filter({ hasText: "Your site" }).waitFor({ timeout: 15000 });
    await p.waitForFunction(() => !cortexa.engine.view.travelling, null, { timeout: 30000 });
    await p.locator(".tag-site.on").filter({ hasText: "Test pad" }).waitFor({ timeout: 15000 });
    if (shots) await p.screenshot({ path: `${shots}/memory-site.png` });
    say("a claimed place says so, and its flag is seen from near by");
    const entry = await p.evaluate(async () => (await (await fetch("/api/industry")).json()).entries.find((e) => e.pads?.some((x) => /39A/.test(x.name))).id);
    await p.evaluate((id) => cortexa.game().set({ selection: { type: "industry", id } }), entry);
    await p.locator(".card .yours button").filter({ hasText: "Test pad" }).waitFor({ timeout: 15000 });
    if (shots) await p.screenshot({ path: `${shots}/memory-entry.png` });
    say("the real launch site names the owner's own pad");
    await p.locator(".rail button").filter({ hasText: /^Fleet/ }).click();
    await p.waitForTimeout(500);
    await p.reload();
    await p.waitForFunction(() => window.cortexa?.game().resumed, null, { timeout: 30000 });
    assert.deepEqual(await p.evaluate(() => { const g = cortexa.game(); return [g.mode, g.selection?.id]; }), ["fleet", entry]);
    const near = await p.evaluate(() => { const v = cortexa.engine.view.pose; return [v.body, Math.abs(v.lat - 28.6) < 0.2]; });
    assert.deepEqual(near, ["earth", true]);
    say("the window opens where it was left: the same page, the same card, the same view");
    await p.getByLabel("Settings").click();
    await p.locator(".settings nav button").filter({ hasText: "Your work" }).click();
    await p.locator(".settings button.link").filter({ hasText: "Test pad" }).first().waitFor({ timeout: 15000 });
    if (shots) await p.screenshot({ path: `${shots}/memory-work.png` });
    say("everything that is kept stands under Settings, Your work");
  },
  async explore({ p, state, say }) {
    await p.locator(".world button").filter({ hasText: /^Mars/ }).first().click();
    await p.waitForFunction(() => cortexa.engine.probe.status.body === "mars" && !cortexa.engine.view.travelling, null, { timeout: 25000 });
    await p.locator(".card h2").filter({ hasText: "Mars" }).waitFor();
    say("travelled to Mars");
    await p.getByLabel("Search").fill("olympus mons");
    await p.locator(".found button").first().click();
    await p.waitForFunction(() => Math.abs(cortexa.engine.probe.status.lat - 18.65) < 1.5 && !cortexa.engine.view.travelling, null, { timeout: 25000 });
    await p.locator(".facts .row").first().waitFor({ timeout: 20000 });
    say("found Olympus Mons and read its report");
    await p.getByRole("tab", { name: "Sources" }).click();
    await p.locator(".sources article").first().waitFor();
    // claim from the card
    await p.getByRole("button", { name: /^Claim (this place|another place here)/ }).click(); // the second when it was claimed in an earlier run
    await p.locator("dialog input").fill(`Summit ${Date.now() % 1000}`);
    await p.getByRole("button", { name: "Claim it" }).click();
    await p.locator(".card .over").filter({ hasText: "Your site" }).waitFor({ timeout: 15000 });
    say("claimed it");
    await p.getByRole("button", { name: "Walk here" }).click();
    await p.waitForFunction(() => cortexa.engine.probe.status.walking, null, { timeout: 20000 });
    const before = await state();
    await p.keyboard.down("KeyW");
    await p.waitForTimeout(1500);
    await p.keyboard.up("KeyW");
    const after = await state();
    assert.notEqual(before.lat.toFixed(7), after.lat.toFixed(7));
    await p.keyboard.press("Space");
    await p.waitForFunction(() => cortexa.engine.view.walk?.height > 0.4, null, { timeout: 4000 });
    say("walked and jumped");
    await p.getByRole("button", { name: "Stop walking" }).click();
    await p.getByLabel("Faster").click();
    await p.getByLabel("Faster").click();
    const t0 = (await state()).time;
    await p.waitForTimeout(1200);
    assert.ok((await state()).time - t0 > 30);
    say("time runs faster when asked");
  },
  /** Days beside the fixed date, and single things with a serial number (D-107). */
  async fleet({ p, say }) {
    await p.locator(".rail button").filter({ hasText: /^Fleet/ }).click();
    const list = p.locator(".things button");
    await list.first().waitFor();
    assert.ok((await list.count()) >= 28, "the real boosters stand there");
    await list.filter({ hasText: "B1067" }).click();
    await p.locator("dialog .row").filter({ hasText: "Flights" }).filter({ hasText: /3[7-9]|[4-9]\d/ }).waitFor();
    await p.getByRole("button", { name: "Close", exact: true }).click();
    say("B1067 stands there with its real number of flights");
    await p.locator(".chip").filter({ hasText: "Launch pads" }).click();
    const day = async () => +(await p.locator(".daychip").innerText()).replace(/[^\d.]/g, "");
    const before = await day();
    await list.filter({ hasText: "Launch Complex 36" }).filter({ hasText: before < 31 ? "Damaged" : /Ready|until day/ }).waitFor();
    say(`the pad of New Glenn is ${before < 31 ? "marked as wrecked" : "rebuilt and in use"}`);
    await p.locator(".daychip").click();
    await p.getByLabel("Go on to day").fill(String(Math.ceil(before) + 3));
    await p.getByRole("button", { name: "Go on", exact: true }).click();
    await p.waitForFunction((d) => +document.querySelector(".daychip").textContent.replace(/[^\d.]/g, "") === d, Math.ceil(before) + 3, { timeout: 8000 });
    await p.getByRole("button", { name: "Close", exact: true }).click();
    assert.match(await p.locator(".time .date b").innerText(), /31 December 2026/);
    say("three days passed, and the date stood still");
  },
  /** A payload that is too wide is refused, and one that fits is drawn (D-110). */
  async fit({ p, say }) {
    await p.evaluate(() => cortexa.game().set({ mode: "test", open: true, launch: { rocket: "falcon-9" } }));
    const f = p.locator(".panel");
    await f.getByLabel("Height, folded").fill("6");
    await f.getByLabel("Greatest width").fill("5");
    await f.locator(".fitting b").filter({ hasText: "It does not fit" }).waitFor({ timeout: 10000 });
    assert.match(await f.locator(".fitting").innerText(), /35 cm too wide[\s\S]*New Glenn/);
    assert.ok(await f.getByRole("button", { name: "Calculate beforehand" }).isDisabled());
    say("5 m are refused under the fairing of Falcon 9, and New Glenn is named");
    await f.getByLabel("Greatest width").fill("4.4");
    await f.locator(".fitting b").filter({ hasText: /^It fits/ }).waitFor({ timeout: 10000 });
    await f.locator(".fit-drawing").waitFor();
    assert.ok(await f.getByRole("button", { name: "Calculate beforehand" }).isEnabled());
    say("4.4 m fit, and the drawing shows it");
  },
  /** The same booster again: after its way, not before; and one that is used up is gone (D-111). */
  async booster({ p, say }) {
    const form = async () => { await p.evaluate(() => cortexa.game().set({ mode: "test", open: true, testId: null, launch: null })); await p.evaluate(() => cortexa.game().set({ launch: { rocket: "falcon-9" } })); await p.locator("label.field").filter({ hasText: /^Booster/ }).locator("select").waitFor({ timeout: 20000 }); };
    await form();
    const list = p.locator("label.field").filter({ hasText: /^Booster/ }).locator("select");
    const ready = await list.evaluate((e) => [...e.options].filter((o) => /flights, ready/.test(o.textContent)).map((o) => [o.value, o.textContent.split(":")[0]]));
    assert.ok(ready.length > 3, "boosters stand ready in Florida");
    const [id, name] = ready.at(-1);
    await list.selectOption(id);
    await fly(p);
    await p.getByText(`with ${name}`).waitFor({ timeout: 90000 });
    say(`${name} has flown`);
    await form();
    await p.locator("label.field").filter({ hasText: /^Booster/ }).locator("select").selectOption(id);
    await p.locator(".stands-in-the-way").filter({ hasText: /not (ready|free) yet/ }).waitFor({ timeout: 8000 });
    assert.ok(await p.getByRole("button", { name: "Fly it", exact: true }).isDisabled());
    say("it cannot fly again on the same day");
    await p.getByRole("button", { name: "Calculate beforehand" }).click();
    await p.getByText("It used nothing and left nothing").waitFor({ timeout: 90000 });
    say("a calculation beforehand is possible all the same, and leaves nothing");
    await p.locator(".rail button").filter({ hasText: /^Fleet/ }).click();
    await p.locator(".things button").filter({ hasText: name }).click();
    await p.locator("dialog").filter({ hasText: "From the landing to the next lift-off" }).waitFor();
    await p.locator("dialog").filter({ hasText: /At sea, towed to port 3 d|Made safe/ }).waitFor();
    say("its way back stands in its history, step by step");
  },
  /** A satellite serves nobody until it is put into service, heard, licensed and used (D-112). */
  async service({ p, say }) {
    await p.evaluate(() => cortexa.game().set({ mode: "test", open: true, testId: null, launch: { rocket: "falcon-9" } }));
    await p.locator(".panel").getByLabel("Name of this flight").count();
    await fly(p);
    await p.getByRole("button", { name: "Watch it" }).waitFor({ timeout: 90000 });
    await p.locator(".rail button").filter({ hasText: /^Fleet/ }).click();
    await p.getByRole("button", { name: "In orbit" }).click();
    await p.locator(".things button").filter({ hasText: "Launched, not in service" }).first().click();
    const d = p.locator("dialog");
    await d.locator(".needs li.bad").nth(4).waitFor();
    assert.match(await d.locator(".service").innerText(), /Serves 0 %/);
    say("a satellite that was just launched serves nobody; all five needs are open");
    await d.locator("label.field").filter({ hasText: /^What it is for/ }).locator("select").selectOption("observation");
    await d.getByRole("button", { name: "Begin the commissioning" }).click();
    await p.locator(".toasts").filter({ hasText: "no control station" }).waitFor({ timeout: 8000 });
    say("without a control station it cannot be commanded");
    for (const which of ["Stations that command it", "Stations that receive its data"]) {
      const s = d.locator("details").filter({ hasText: which });
      await s.locator("summary").click();
      await s.locator(".chip").filter({ hasText: "South Point" }).click();
      await s.locator(".chip.on").filter({ hasText: "South Point" }).waitFor();
      await s.locator(".chip").filter({ hasText: "Clewiston" }).click();
      await s.locator(".chip.on").filter({ hasText: "Clewiston" }).waitFor();
    }
    await d.locator(".passes .heard").first().waitFor();
    await d.getByRole("button", { name: "Begin the commissioning" }).click();
    await d.locator(".service").filter({ hasText: "Being put into service" }).waitFor({ timeout: 8000 });
    await d.getByRole("button", { name: /^Go on to day/ }).click();
    await d.locator(".needs li.good").filter({ hasText: "Commissioning" }).waitFor({ timeout: 8000 });
    say("two stations hear it, and after three months it is commissioned");
    if (shots) await p.screenshot({ path: `${shots}/service.png` });
    assert.match(await d.locator(".service").innerText(), /Serves 0 %/);
    await d.getByRole("button", { name: "Close", exact: true }).click();
    await p.getByRole("button", { name: "Ask for a licence" }).click();
    await d.getByLabel("Greatest size of one").fill("0.03");
    await d.getByRole("button", { name: /^Ask/ }).click();
    await p.locator(".toasts").filter({ hasText: "hardly be tracked" }).waitFor({ timeout: 8000 });
    await d.getByLabel("Greatest size of one").fill("2");
    await d.getByRole("button", { name: /^Ask/ }).click();
    await p.locator(".things").filter({ hasText: /Answer on day/ }).waitFor({ timeout: 8000 });
    say("it still serves nobody: the licence takes eight months, and one for three centimetres would be refused");
  },
  /** The date that stands still (D-79). */
  async clocks({ p, state, say }) {
    const date = () => p.locator(".time .date b").innerText();
    const go = async (body, lat, lon) => {
      await p.evaluate(([body, lat, lon]) => cortexa.engine.view.go({ body, lat, lon, range: 5000, tilt: 40 }, 0.4), [body, lat, lon]);
      await p.waitForFunction((b) => cortexa.engine.probe.status.body === b && !cortexa.engine.view.travelling, body, { timeout: 25000 });
      await p.waitForTimeout(500);
    };
    const drawn = () => p.evaluate(() => { const t = cortexa.engine.view.target(); return cortexa.engine.sunFrom(t.body, t.lat, t.lon).height; });
    for (const [lat, lon] of [[28.6, -80.6], [40.96, 100.29], [-77.8, 166.7], [78.2, 15.6]]) {
      await go("earth", lat, lon);
      assert.ok((await drawn()) > 40, `daylight at ${lat}, ${lon}: ${await drawn()}`);
    }
    say("broad daylight on four continents, even in the polar night");
    await p.getByRole("button", { name: "Night" }).click();
    const until = (low, high) => p.waitForFunction(([low, high]) => { const t = cortexa.engine.view.target(); const h = cortexa.engine.sunFrom(t.body, t.lat, t.lon).height; return h > low && h < high; }, [low, high], { timeout: 30000 });
    await until(-90, -18);
    await p.getByRole("button", { name: "Day", exact: true }).click();
    await until(40, 90);
    say("the night button makes night, and day again");
    for (const [body, lat, lon] of [["moon", 0.67, 23.47], ["mars", -4.59, 137.44]]) {
      await go(body, lat, lon);
      await p.getByRole("button", { name: "Noon" }).click();
      await p.waitForFunction(() => Math.abs(cortexa.engine.probe.status.hour - 12) < 0.1, null, { timeout: 15000 });
      const noon = await drawn();
      await p.getByRole("button", { name: "Midnight" }).click();
      await p.waitForFunction(() => { const h = cortexa.engine.probe.status.hour; return Math.min(h, 24 - h) < 0.1; }, null, { timeout: 15000 });
      const midnight = await drawn();
      assert.ok(noon > 50 && midnight < -50, `${body}: ${noon} at noon, ${midnight} at midnight`);
      assert.equal(await date(), "31 December 2026");
    }
    say("the Moon and Mars have their own days; the date stays");
    const before = (await state()).time;
    await go("earth", 28.6, -80.6);
    await go("mars", -4.59, 137.44);
    assert.ok(Math.abs((await state()).time - before) < 60, "the clock of Mars stood while Earth was looked at");
    say("each clock waits while another world is looked at");
  },
  async build({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Build" }).click();
    await p.locator(".panel select").selectOption({ label: "Test pad" });
    await p.waitForFunction(() => cortexa.engine.probe.status.body === "earth" && !cortexa.engine.view.travelling, null, { timeout: 25000 });
    await p.locator(".tiles button").filter({ hasText: "Habitat" }).click();
    const n = await p.evaluate(async () => (await (await fetch("/api/structures")).json()).length);
    await p.getByRole("button", { name: "Place it" }).click();
    await p.locator(".placing").waitFor({ timeout: 25000 });
    await p.waitForFunction(() => !cortexa.engine.view.travelling);
    await p.waitForTimeout(400);
    await p.mouse.click(760, 330);
    await p.getByLabel("Turn right").click();
    await p.waitForFunction(() => cortexa.game().placing?.set && cortexa.game().placing.heading === 15);
    await p.getByRole("button", { name: "Build here" }).click();
    await p.locator(".toasts").filter({ hasText: "built at Test pad" }).waitFor({ timeout: 20000 });
    const now = await p.evaluate(async () => (await (await fetch("/api/structures")).json()));
    assert.equal(now.length, n + 1);
    say("placed a habitat");
    await p.evaluate((id) => cortexa.game().set({ selection: { type: "structure", id } }), now.at(-1).id);
    await p.getByRole("button", { name: "Remove" }).click();
    await p.getByRole("button", { name: "Yes, remove it" }).click();
    await p.locator(".toasts").filter({ hasText: "removed" }).getByRole("button", { name: "Put it back" }).click();
    await p.waitForFunction(async (want) => (await (await fetch("/api/structures")).json()).length === want, n + 1, { timeout: 10000 });
    say("removed it and put it back");
  },
  /** A real rocket to orbit, watched, repeated and compared. */
  async fly({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Test" }).click();
    await p.locator(".starts button").filter({ hasText: "Flight" }).click();
    const form = p.locator(".panel");
    await choose(form, "Kind of flight", /^To Earth orbit/);
    await choose(form, "Which", /^Falcon 9 Block 5/);
    await choose(form, "From", /^Test pad/);
    await fly(p);
    await p.getByRole("button", { name: "Watch it" }).waitFor({ timeout: 90000 });
    assert.ok((await p.locator(".events li").count()) >= 5);
    await p.locator(".chart svg").first().waitFor();
    say("calculated a flight to orbit and read the result");
    await p.getByRole("button", { name: "Watch it" }).click();
    await p.waitForFunction(() => cortexa.engine.probe.status.flight?.phase === "climb", null, { timeout: 60000 });
    await p.locator(".flight .pick select").selectOption({ label: "10×" });
    await p.waitForFunction(() => cortexa.engine.probe.status.flight?.height > 3000, null, { timeout: 40000 });
    if (shots) await p.screenshot({ path: `${shots}/fly.png` });
    await p.getByLabel("To the next event").click();
    await p.locator(".flight .clock").click();
    await p.locator(".flight li button").filter({ hasText: "First stage has burnt out" }).click();
    await p.waitForFunction(() => { const f = cortexa.game().flight.show.file; const e = f.events.find((x) => x.kind === "dropped"); return cortexa.engine.probe.status.flight.t > e.t + 1; }, null, { timeout: 40000 });
    say("watched it climb and drop its first stage");
    await p.getByLabel("Leave the flight").click();
    await p.locator(".outcome").waitFor();
    assert.ok(await p.evaluate(() => !cortexa.engine.probe.status.free));
    await p.getByRole("button", { name: "Calculate it again" }).click();
    await p.waitForTimeout(500);
    await p.waitForFunction(() => !document.querySelector(".panel .btn[aria-busy=true]"), null, { timeout: 60000 });
    await p.locator(".back").click();
    const boxes = p.locator(".run input");
    await boxes.nth(0).check();
    await boxes.nth(1).check();
    await p.getByRole("button", { name: "Compare 2" }).click();
    await p.locator(".panel table tr").nth(3).waitFor();
    say("flew it again and compared the two");
  },
  /** To the surface of Mars, from the entry in the register to the lander that stands there afterwards. */
  async journey({ p, state, say }) {
    await p.evaluate(() => cortexa.game().set({ selection: { type: "industry", id: "falcon-heavy" } }));
    await p.locator(".card").getByRole("button", { name: "Fly it" }).click();
    const form = p.locator(".panel");
    await choose(form, "Kind of flight", /^A landing on Mars/);
    await choose(form, "Landing place", /^Jezero/);
    await p.waitForFunction(() => document.querySelector(".panel .stands-in-the-way") || !document.querySelector(".panel .foot .actions .btn")?.disabled, null, { timeout: 15000 });
    await fly(p);
    await p.getByRole("button", { name: "Watch it" }).waitFor({ timeout: 110000 });
    say("Mars can be left for at once");
    const stood = (await state()).time;
    await p.getByRole("button", { name: "Watch it" }).click();
    await p.waitForFunction(() => cortexa.game().flight?.ready, null, { timeout: 60000 });
    await p.locator(".flight .clock").click();
    await p.locator(".flight li button").filter({ hasText: "Parachute opens" }).click();
    await p.waitForFunction(() => cortexa.engine.probe.status.free && cortexa.engine.player.world === "mars" && cortexa.engine.view.pose.body === "mars", null, { timeout: 40000 });
    if (shots) await p.screenshot({ path: `${shots}/journey.png` });
    await p.getByLabel("Leave the flight").click();
    await p.waitForFunction((t) => !cortexa.engine.probe.status.free && Math.abs(cortexa.engine.probe.status.time - t) < 600, stood, { timeout: 25000 });
    say("the flight ran on its own time; afterwards the world stands as it stood");
    await p.locator(".panel .link").filter({ hasText: "on Mars" }).first().click();
    await p.locator(".card .over").filter({ hasText: "Standing on Mars" }).waitFor({ timeout: 15000 });
    await p.waitForFunction(() => cortexa.engine.fleet.near && !cortexa.engine.view.travelling, null, { timeout: 60000 });
    say("the lander stands on Mars");
  },
  /** A flight that may not be made stays on the ground, and one that is lost says where its pieces fall. */
  async safety({ p, say }) {
    const fail = (launch) => p.evaluate((l) => cortexa.game().set({ mode: "test", open: true, testId: null, launch: l }), launch);
    await fail({ plan: { rocket: { register: "falcon-9" }, pad: { world: "earth", latitude: 31.9, longitude: 34.7, name: "A hill in the east" }, payload_kg: 5000, steps: [], orbit: { height_km: 300 }, wind: "none" } });
    const panel = p.locator(".panel");
    await fly(p);
    await panel.locator(".outcome").filter({ hasText: "may not be made" }).waitFor({ timeout: 90000 });
    await panel.locator(".allowed li.bad").filter({ hasText: "People below" }).waitFor();
    if (shots) await p.screenshot({ path: `${shots}/safety-refused.png` });
    say("a launch over towns is refused, with its number");
    await panel.locator("summary").filter({ hasText: "If it burst on its pad" }).click();
    await panel.getByText("The fireball is about").waitFor();
    await fail({ rocket: "falcon-9", cause: { cause: "software", stage: 0, at: 0.5, size: 1 } });
    await fly(p);
    await panel.locator(".outcome").filter({ hasText: "All signals end" }).waitFor({ timeout: 90000 });
    await panel.getByText("Where its pieces come down").waitFor();
    if (shots) { await panel.getByText("Where its pieces come down").scrollIntoViewIfNeeded(); await p.screenshot({ path: `${shots}/safety-debris.png` }); }
    say("a lost rocket says where its pieces fall, and when");
    // the closed sea and air on the globe (D-121)
    await panel.locator("details.closed > summary").click();
    await panel.locator("details.closed li").filter({ hasText: "Closed for aircraft" }).waitFor();
    await panel.getByRole("button", { name: "Show them on the globe" }).click();
    await p.locator(".shardbar").filter({ hasText: "Closed for this launch" }).waitFor();
    await p.waitForFunction(() => !cortexa.engine.view.travelling, null, { timeout: 60000 });
    await p.waitForTimeout(4000);
    if (shots) await p.screenshot({ path: `${shots}/safety-closed.png` });
    await p.locator(".shardbar").getByRole("button", { name: "Take them away" }).click();
    say("the closed sea and air are outlined on the globe");
  },
  /** A craft in orbit breaks up: what it would do, then what it does, and its fragments round the Earth. */
  async orbit({ p, say }) {
    await p.evaluate(() => cortexa.game().set({ mode: "test", open: true, testId: null, launch: { rocket: "falcon-9" } }));
    await fly(p);
    await p.getByRole("button", { name: "Watch it" }).waitFor({ timeout: 90000 });
    await p.locator(".rail button").filter({ hasText: /^Fleet/ }).click();
    await p.getByRole("button", { name: "In orbit" }).click();
    await p.getByRole("button", { name: "Fragments and rules" }).click();
    await p.locator(".things button").filter({ hasText: "manoeuvres a year" }).first().click();
    const d = p.locator("dialog");
    await d.locator(".needs li").nth(2).waitFor();
    await d.getByRole("button", { name: "Calculate it" }).click();
    await d.getByText("What it does to others").waitFor({ timeout: 20000 });
    await d.locator(".chart").waitFor();
    if (shots) await p.screenshot({ path: `${shots}/orbit-what.png` });
    say("what a break-up would do is calculated, and nothing has happened");
    await d.getByRole("button", { name: "Let it happen" }).click();
    await d.getByRole("button", { name: "Yes, let it happen" }).click();
    await d.getByText("How it looks after").waitFor({ timeout: 20000 });
    await d.getByRole("button", { name: "1 day", exact: true }).click();
    await d.getByText(/are drawn/).waitFor({ timeout: 20000 });
    await d.getByRole("button", { name: "Look at it round the Earth" }).click();
    await p.locator(".shardbar").waitFor();
    await p.waitForTimeout(6000);
    if (shots) await p.screenshot({ path: `${shots}/orbit-cloud.png` });
    await p.getByRole("button", { name: "Take them away" }).click();
    await p.locator(".things button").filter({ hasText: "left" }).first().waitFor();
    say("it broke up, its fragments were drawn, and the record keeps it");
  },
  /** A flight is heard where the camera stands, and falls silent in space. */
  async sound({ p, say }) {
    await p.evaluate(() => cortexa.game().set({ mode: "test", open: true, testId: null, launch: { rocket: "falcon-9" } }));
    await fly(p);
    await p.getByRole("button", { name: "Watch it" }).click({ timeout: 90000 });
    await p.waitForFunction(() => cortexa.game().flight?.ready, null, { timeout: 90000 });
    await p.waitForFunction(() => (cortexa.engine.speaker.heard?.db ?? 0) > 120, null, { timeout: 60000 });
    const first = await p.evaluate(() => cortexa.engine.speaker.heard);
    assert.ok(first.hz > 10 && first.hz < 40, `pitch ${first.hz}`);
    await p.locator(".flight dl").filter({ hasText: "Heard here" }).filter({ hasText: "dB" }).waitFor({ timeout: 10000 });
    say(`it is heard beside the pad: ${Math.round(first.db)} dB at ${Math.round(first.hz)} Hz`);
    await p.getByRole("button", { name: "Turn the sound off" }).click();
    assert.equal(await p.evaluate(() => cortexa.engine.speaker.on), false);
    await p.getByRole("button", { name: "Turn the sound on" }).click();
    await p.locator(".flight .clock").click();
    await p.locator(".flight li button").last().click();
    await p.waitForFunction(() => cortexa.game().status?.flight && cortexa.engine.speaker.heard === null, null, { timeout: 40000 });
    say("in space it is silent");
    await p.getByLabel("Leave the flight").click();
  },
  /** The real Starship flights, a depot that loses propellant, and a flight with objectives. */
  async starship({ p, say }) {
    await p.evaluate(() => cortexa.game().set({ mode: "programmes", open: true, programme: null }));
    const panel = p.locator(".panel");
    await panel.getByRole("button", { name: /Starship, flight by flight/ }).click();
    const d = p.locator("dialog");
    await d.getByRole("button", { name: "The sixteen flights" }).click();
    await d.locator(".link").filter({ hasText: "Flight 14" }).click();
    await d.locator(".goals li").filter({ hasText: "Six orbits" }).filter({ hasText: "Missed" }).waitFor();
    say("the real flights stand there with what they were to show");
    await d.locator(".link").filter({ hasText: "Flight 16" }).click();
    await d.locator("tr").filter({ hasText: "It is down" }).filter({ hasText: "6:29" }).waitFor();
    if (shots) await p.screenshot({ path: `${shots}/starship-real.png` });
    await d.getByRole("button", { name: "Fly it in Cortexa" }).click();
    await panel.getByText("What is assumed in this plan").waitFor();
    await panel.locator("details").filter({ hasText: "Name of this flight" }).locator("summary").first().click();
    assert.match(await panel.getByLabel("Name of this flight").inputValue(), /flight 16, flown again/);
    say("a real flight stands ready to be flown again, beside its published time line");
    await p.evaluate(() => cortexa.game().set({ mode: "programmes", open: true, programme: null, launch: null }));
    await panel.getByRole("button", { name: /Starship, flight by flight/ }).click();
    await d.getByRole("button", { name: "Depot", exact: true }).click();
    await d.locator(".outcome.good").filter({ hasText: "tankers in" }).waitFor();
    if (shots) await p.screenshot({ path: `${shots}/starship-depot.png` });
    await d.getByRole("button", { name: "What comes next" }).click();
    await d.getByRole("button", { name: "Prepare a flight from Florida" }).click();
    say("the number of tankers is calculated from four figures that nobody has published");
    await panel.locator("summary").filter({ hasText: "Objectives" }).click();
    await panel.getByLabel("Add an objective").selectOption("orbit");
    await panel.getByLabel("Add an objective").selectOption("landing");
    await fly(p);
    await panel.getByText(/Objectives: \d of 2 met/).waitFor({ timeout: 90000 });
    await panel.locator(".goals .mark").nth(1).waitFor();
    if (shots) await p.screenshot({ path: `${shots}/starship-goals.png` });
    say("its objectives were scored");
  },
  /** A rocket that fails for a reason nobody has set, the search for it, and the way back to flight. Then the known faults. */
  async faults({ p, say }) {
    await p.evaluate(() => cortexa.game().set({ mode: "faults", open: true }));
    const panel = p.locator(".panel");
    await panel.getByText("In drills with 166 hidden faults").waitFor();
    await panel.getByRole("button", { name: "Known faults" }).click();
    await panel.locator(".link").filter({ hasText: "A tank bursts from within" }).first().click();
    await p.locator("dialog").getByText("What can show it before the flight").waitFor();
    await p.locator("dialog").locator(".link").filter({ hasText: "CRS-7" }).click();
    await p.locator("dialog").getByRole("button", { name: "Fly it in Cortexa" }).click();
    say("a known fault leads to the real flight that it ended");
    await panel.locator("details.care > summary").click();
    await panel.locator(".sheet li").nth(12).waitFor();
    await panel.locator(".tick").filter({ hasText: "Proof test of the tanks" }).locator("input").check();
    await panel.locator(".sheet li").filter({ hasText: "A tank bursts" }).filter({ hasText: "80 %" }).waitFor();
    await panel.locator(".tick").filter({ hasText: "Large set of instruments" }).locator("input").check();
    if (shots) await p.screenshot({ path: `${shots}/faults-sheet.png` });
    await fly(p);
    await panel.locator(".outcome, .verdict").filter({ hasText: "All signals end" }).first().waitFor({ timeout: 90000 });
    await panel.locator("summary").filter({ hasText: "Instruments" }).click();
    await panel.locator(".readings .chart").first().waitFor();
    say("the tank burst, and the readings end with it; nothing showed before");
    // a craft that is lost on its landing, as a real one was (D-118)
    await p.evaluate(() => cortexa.game().set({ mode: "faults", open: true, testId: null }));
    await panel.getByRole("button", { name: "Known faults" }).click();
    await panel.locator(".link").filter({ hasText: "Hakuto-R 1" }).click();
    await p.locator("dialog").getByRole("button", { name: "Fly it in Cortexa" }).click();
    await panel.locator("details").filter({ hasText: "Name of this flight" }).locator("summary").first().click();
    await panel.getByLabel("Failure of the craft").locator('option[value="terrain"]').waitFor({ state: "attached", timeout: 20000 });
    assert.equal(await panel.getByLabel("Failure of the craft").inputValue(), "terrain");
    await fly(p);
    await panel.locator(".outcome, .verdict").filter({ hasText: "above the ground for" }).first().waitFor({ timeout: 120000 });
    await panel.locator("summary").filter({ hasText: "Instruments" }).click();
    await panel.getByText("Height by its own instruments").first().waitFor();
    if (shots) await p.screenshot({ path: `${shots}/faults-hakuto.png` });
    say("a lander hung above a cliff until it was empty, as Hakuto-R 1 did, and its instruments tell it");
    // now a rocket in which something is wrong that nobody has told
    const hidden = await p.evaluate(async () => {
      const api = (path, body) => fetch(`/api${path}`, body ? { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) } : undefined).then((r) => r.json());
      const project = cortexa.game().project;
      const wait = (ms) => new Promise((r) => setTimeout(r, ms));
      for (let i = 0; i < 60; i++) {
        const open = (await api("/faults")).inquiries.filter((q) => q.state === "open" && q.grounds);
        if (open.length) return open[0].id;
        const r = await api("/flights/fly", { project_id: project, plan: { rocket: { register: ["firefly-alpha", "electron", "angara-a5", "zhuque-3"][i % 4] }, pad: { place: ["vandenberg", "mahia", "plesetsk", "jiuquan"][i % 4], pad: ["slc-2w", "lc-1a", "35-1", "ls-96b"][i % 4] }, payload_kg: 100, steps: [], things: { instruments: "full" } } });
        if (!r.job_id) { const day = r.detail?.day ?? r.day; await api("/yard/day", { to: day ?? (await api("/yard")).day + 20 }); continue; }
        for (let k = 0; k < 100; k++) { await wait(500); const j = (await api("/jobs")).find((x) => x.id === r.job_id); if (j?.experiment_id) break; }
      }
      return null;
    });
    assert.ok(hidden, "no flight failed by itself in sixty");
    await p.evaluate((id) => cortexa.game().set({ mode: "faults", open: true, testId: null, inquiry: id }), hidden);
    const d = p.locator("dialog");
    await d.locator(".branches").first().waitFor();
    if (shots) await p.screenshot({ path: `${shots}/faults-inquiry.png` });
    const one = d.locator(".branches").first();
    await one.locator("summary").click();
    await one.getByRole("button", { name: "Does it agree?" }).first().click();
    await one.locator("li.bad, li.good, li.warn").first().waitFor({ timeout: 15000 });
    say("a branch of the fault tree was compared with the readings");
    await d.getByRole("button", { name: "Give up and show the cause" }).click();
    await d.getByRole("button", { name: "Yes, show me the cause" }).click();
    await d.getByText("The cause, revealed").waitFor();
    await d.locator(".chips .chip").first().click();
    await d.getByRole("button", { name: "Change it and show it in a test" }).click();
    await d.getByText("may fly again").waitFor({ timeout: 15000 });
    if (shots) await p.screenshot({ path: `${shots}/faults-closed.png` });
    await d.getByRole("button", { name: "Close", exact: true }).click();
    await panel.getByRole("button", { name: "Your cases" }).click();
    await panel.locator(".link").filter({ hasText: "Revealed" }).first().waitFor();
    say("the cause was revealed, something was changed and shown, and the type may fly again");
  },
  /** A resting picture is laid over itself many times: the ground must not move on beneath it. Then the prepared flight to the station, and a film of it. */
  async film({ p, say }) {
    await p.evaluate(() => cortexa.engine.view.put({ ...cortexa.engine.view.pose, body: "earth", lat: 28.628, lon: -80.62, range: 1100, tilt: 45, heading: 0 }));
    await p.waitForFunction(() => cortexa.engine.refined >= 3 && cortexa.engine.clock.playing, null, { timeout: 90000 });
    const slip = () => p.evaluate(() => { // metres between where the camera is and where it would stand if it went with the ground that is being drawn
      const e = cortexa.engine, [x, y, z, w] = e.turnOf("earth"), [a, b, c] = e.view.local;
      const t = [2 * (y * c - z * b), 2 * (z * a - x * c), 2 * (x * b - y * a)];
      return { n: e.refined, off: Math.hypot(a + w * t[0] + y * t[2] - z * t[1] - e.view.at[0], b + w * t[1] + z * t[0] - x * t[2] - e.view.at[1], c + w * t[2] + x * t[1] - y * t[0] - e.view.at[2]) };
    });
    const first = await slip();
    await p.waitForFunction((n) => cortexa.engine.refined > n + 1, first.n, { timeout: 60000 });
    const later = await slip();
    assert.ok(first.off < 0.5 && later.off < 0.5, `the ground slips by ${first.off} and ${later.off} m`);
    say("the ground stands still while the resting picture is refined");
    await p.locator(".rail button").filter({ hasText: "Test" }).click();
    await p.locator(".starts button").filter({ hasText: "Flight" }).click();
    const form = p.locator(".panel");
    await choose(form, "Kind of flight", /^To a space station/);
    await p.locator(".panel .hint").filter({ hasText: "Pacific Ocean off California" }).waitFor({ timeout: 15000 });
    await fly(p);
    await p.locator(".panel .job").filter({ hasText: "seconds so far" }).waitFor({ timeout: 5000 });
    await p.getByRole("button", { name: "Watch it" }).waitFor({ timeout: 90000 });
    assert.match(await p.locator(".outcome").innerText(), /Lands on the Earth/);
    say("the prepared Falcon 9 flight takes Dragon to the station and home");
    await p.getByRole("button", { name: "Watch it" }).click();
    await p.waitForFunction(() => cortexa.game().flight?.ready, null, { timeout: 90000 });
    await p.evaluate(() => { const e = cortexa.engine; e.auto = false; e.clock.change(1, false); e.clock.leave(cortexa.game().flight.show.liftoff + 6); }); // six seconds after lift-off, and the clock stands
    await p.locator(".flight").getByRole("button", { name: "Film", exact: true }).click();
    const bar = p.locator(".photobar");
    await bar.locator("select").selectOption("short");
    await bar.getByRole("button", { name: "Quick" }).click();
    await bar.getByRole("button", { name: "Make the film" }).click();
    await p.waitForFunction(() => cortexa.engine.filming && cortexa.engine.speaker.tape?.length > 3, null, { timeout: 60000 });
    await p.waitForTimeout(9000);
    await bar.getByRole("button", { name: "Stop and keep it" }).click({ timeout: 60000 });
    await p.waitForFunction(() => { const v = document.querySelector(".cinema video"); return v && v.videoWidth === 1280 && v.duration > 0 && !v.error; }, null, { timeout: 60000 });
    assert.equal(await p.locator(".cinema a").innerText(), "Save to Downloads");
    // it can be heard: the file is decoded again, and there is something in it
    await p.locator(".cinema").getByText("with sound").waitFor();
    const loud = await p.evaluate(async () => {
      const b = await (await fetch(document.querySelector(".cinema video").src)).arrayBuffer();
      const a = await new OfflineAudioContext(1, 48000, 48000).decodeAudioData(b);
      const d = a.getChannelData(0);
      return { seconds: a.duration, film: document.querySelector(".cinema video").duration, end: Math.sqrt(d.slice(-24000).reduce((s, x) => s + x * x, 0) / 24000) };
    });
    assert.ok(Math.abs(loud.seconds - loud.film) < 0.3 && loud.end > 0.02, JSON.stringify(loud));
    say(`the film has sound: ${loud.seconds.toFixed(1)} s`);
    if (shots) await p.screenshot({ path: `${shots}/film.png` });
    await p.locator(".cinema").getByRole("button", { name: "Close" }).click();
    await p.getByLabel("Leave the flight").click();
    say("made a film of it and played it");
  },
  /** The first stage of a Falcon 9 comes back and stands on its landing place (D-97). */
  async return({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Test" }).click();
    await p.locator(".starts button").filter({ hasText: "Flight" }).click();
    const form = p.locator(".panel");
    await choose(form, "Kind of flight", /^To Earth orbit/);
    await choose(form, "Which", /^Falcon 9 Block 5/);
    const after = form.locator("label.field").filter({ hasText: /^First stage afterwards/ }).locator("select");
    assert.equal(await after.inputValue(), "pad");
    await choose(form, "First stage afterwards", /^Lands on a ship/);
    await choose(form, "First stage afterwards", /^Lands back at the launch site/);
    if (shots) await after.evaluate((e) => e.scrollIntoView({ block: "center" })), await p.screenshot({ path: `${shots}/return-form.png` });
    await fly(p);
    await p.getByRole("button", { name: "Watch it" }).waitFor({ timeout: 90000 });
    const back = p.locator("section").filter({ hasText: "First stage, on its way back" });
    assert.match(await back.innerText(), /Landing Zone 2/);
    if (shots) await back.evaluate((e) => e.scrollIntoView()), await p.screenshot({ path: `${shots}/return-result.png` });
    say("chose the way back and read where the stage lands");
    await p.getByRole("button", { name: "Watch it" }).click();
    await p.waitForFunction(() => cortexa.game().flight?.ready, null, { timeout: 90000 });
    await p.locator(".flight").getByRole("button", { name: "First stage", exact: true }).click();
    await p.waitForFunction(() => cortexa.engine.flightNow.phase === "return", null, { timeout: 60000 });
    const to = await p.evaluate(() => { const e = cortexa.engine, h = e.returns[0]; e.clock.leave(cortexa.game().flight.show.liftoff + h.to - 12); return h.to; });
    await p.waitForFunction((to) => cortexa.engine.flightNow.t > to + 1 && cortexa.engine.flightNow.name === "Landed", to, { timeout: 90000 });
    const off = await p.evaluate(() => { const s = cortexa.engine.probe.status; return Math.hypot((s.lat - 28.48778) * 111, (s.lon + 80.54491) * 98); });
    assert.ok(off < 1, `the camera is ${off} km from the landing place`);
    if (shots) await p.waitForTimeout(6000), await p.screenshot({ path: `${shots}/return-landed.png` });
    say("watched it land and stand");
    await p.locator(".flight").getByRole("button", { name: "Film", exact: true }).click();
    assert.equal(await p.locator(".photobar select").first().inputValue(), "home");
    say("a film of the landing is offered");
  },
  /** The towers of the real launch pads (D-98): they stand, the page says how high, and a rocket stands clear among them. */
  async pads({ p, say }) {
    await p.getByRole("textbox", { name: "Search", exact: true }).fill("Launch Complex 39B");
    await p.locator(".found button").first().click();
    await p.locator(".list button.link").filter({ hasText: "Launch Complex 39B" }).click();
    await p.waitForFunction(() => { const s = cortexa.engine.padSites.get("ksc/lc-39b"); return s?.ready && s.site.group.visible && !cortexa.engine.view.travelling; }, null, { timeout: 60000 });
    if (shots) await p.waitForTimeout(5000), await p.screenshot({ path: `${shots}/pads.png` });
    const high = await p.evaluate(() => cortexa.engine.padSites.get("ksc/lc-39b").site.high);
    assert.ok(Math.abs(high - 178.9) < 0.1);
    say("the towers of pad 39B stand");
    const page = p.locator("details.stage").filter({ hasText: "Launch Complex 39B" });
    await page.locator("summary").click();
    assert.match(await page.innerText(), /Tower of Mobile Launcher 1[\s\S]*119\.5 m[\s\S]*Lightning tower, 3 of them[\s\S]*178\.9 m/);
    if (shots) await page.evaluate((e) => e.scrollIntoView()), await p.screenshot({ path: `${shots}/pads-page.png` });
    say("the page says how high they are");
  },
  /** The wind above the pad (D-99): chosen in the form, read on the page, and gone where nobody has measured it. */
  async wind({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Test" }).click();
    await p.locator(".starts button").filter({ hasText: "Flight" }).click();
    const form = p.locator(".panel");
    await choose(form, "Kind of flight", /^To Earth orbit/);
    await choose(form, "Which", /^Falcon 9 Block 5/);
    const above = form.locator("label.field").filter({ hasText: /^Wind above the pad/ }).locator("select");
    assert.equal(await above.inputValue(), "middling");
    await choose(form, "Wind above the pad", /^One day in 20:/);
    await form.getByText(/As a weather balloon from Cape Kennedy.*measured it on 19 December 2009/).waitFor();
    if (shots) await above.evaluate((e) => e.scrollIntoView({ block: "center" })), await p.screenshot({ path: `${shots}/wind-form.png` });
    say("the wind of a real day is offered with its date and its station");
    await fly(p);
    await p.getByRole("button", { name: "Watch it" }).waitFor({ timeout: 90000 });
    const at = p.locator("section").filter({ hasText: "The climb in the wind" });
    const text = await at.innerText();
    assert.match(text, /19 December 2009/);
    const load = Number(/Load of the wind\s+(\d+) kPa/.exec(text)?.[1]);
    assert.ok(load > 100 && load < 220, `the load of the wind is ${load}`);
    assert.match(text, /\d of 8 rockets whose makers state a breaking load/);
    assert.equal(await at.locator("figure.chart").count(), 3);
    if (shots) await at.evaluate((e) => e.scrollIntoView()), await p.screenshot({ path: `${shots}/wind-result.png` });
    say("the page says what the wind did, and what others withstand");
    await p.getByRole("button", { name: "Change something" }).click();
    assert.equal(await above.inputValue(), "strong");
    say("a changed flight keeps its wind");
  },
  /** The last way to the station: too fast a touch is refused, the usual one holds and is seen. */
  async docking({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Test" }).click();
    await p.locator(".starts button").filter({ hasText: "Flight" }).click();
    const form = p.locator(".panel");
    await choose(form, "Kind of flight", /^To a space station/);
    await p.locator(".panel .hint").filter({ hasText: "Pacific Ocean off California" }).waitFor({ timeout: 15000 });
    const meet = p.locator(".planned li").filter({ hasText: "Meet and dock" });
    await meet.locator("button").first().click();
    const touch = meet.locator("label.num").filter({ hasText: "Speed of the first touch" }).locator("input");
    await touch.fill("0.3");
    await fly(p);
    await p.locator(".panel").getByText(/bears at most 0.10 m\/s/).first().waitFor({ timeout: 90000 });
    say("a touch at 30 cm/s does not dock, and the limit is named");
    await p.getByRole("button", { name: "Change something" }).click();
    await meet.locator("button").first().click();
    await touch.fill("");
    await fly(p);
    const at = p.locator("section").filter({ hasText: "Docking with International Space Station" });
    await at.locator("table.touch").waitFor({ timeout: 90000 });
    const speed = Number(/Closing speed\s+([\d.]+) cm/.exec(await at.innerText())?.[1]);
    assert.ok(speed >= 5 && speed <= 10, `the first touch comes at ${speed} cm/s`);
    assert.equal(await at.locator("figure.chart").count(), 3);
    if (shots) await at.evaluate((e) => e.scrollIntoView()), await p.screenshot({ path: `${shots}/docking.png` });
    say("the page shows the way in, the touch and its limits");
    await p.getByRole("button", { name: "Watch it" }).click();
    await p.waitForFunction(() => cortexa.game().flight?.ready, null, { timeout: 60000 });
    await p.evaluate(() => { const f = cortexa.game().flight.show, a = f.file.stretches.find((s) => s.kind === "approach"); cortexa.engine.clock.change(1, false); cortexa.engine.clock.leave(f.liftoff + a.t.at(-1) - 100); });
    await p.locator(".flight dl div").filter({ hasText: "To the port" }).waitFor({ timeout: 30000 });
    const far = await p.evaluate(() => cortexa.engine.flightNow.port);
    assert.ok(far > 2 && far < 12, `it stands ${far} m from the port`);
    say("the ship is seen on its last metres, with the distance to the port");
    await p.getByLabel("Leave the flight").click();
  },
  /** The Apollo rover finds its way over the measured ground, and the way is drawn there. */
  async drive({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Test" }).click();
    await p.locator(".starts button").filter({ hasText: "Drive" }).click();
    await p.getByRole("button", { name: "Find the way" }).click();
    await p.getByRole("button", { name: "Show it on the ground" }).waitFor({ timeout: 110000 });
    const page = await p.locator(".panel").innerText();
    assert.match(page, /The way on the map\s+7\.\d+ km/);
    assert.match(page, /Its battery holds\s+8,712 Wh/);
    say("the way from the lander of Apollo 17 to station 2 is found");
    await p.getByRole("button", { name: "Show it on the ground" }).click();
    await p.waitForFunction(() => cortexa.engine.route?.mesh.visible, null, { timeout: 60000 });
    say("it is drawn on the ground of the Moon");
    await p.getByRole("button", { name: "← Test" }).click();
    await p.waitForFunction(() => !cortexa.engine.route, null, { timeout: 10000 });
  },
  /** Starship goes up and comes home; its engines hold it, and it lands at its tower. */
  async ship({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Test" }).click();
    await p.locator(".starts button").filter({ hasText: "Flight" }).click();
    const form = p.locator(".panel");
    await choose(form, "Kind of flight", /^Starship to orbit and back/);
    await p.locator(".panel .hint").filter({ hasText: "at the tower of the Starship pad" }).waitFor({ timeout: 15000 });
    await fly(p);
    await p.getByRole("button", { name: "Watch it" }).waitFor({ timeout: 110000 });
    const page = await p.locator(".panel").innerText();
    assert.match(page, /Lands on the Earth at 28\.608/);
    assert.match(page, /Held upright by its engines/);
    assert.match(page, /Lift-off beside the tower/);
    say("it comes back to the pad from which it started, and the page says how it was held upright");
    await p.getByRole("button", { name: "Watch it" }).click();
    await p.waitForFunction(() => cortexa.game().flight?.ready, null, { timeout: 60000 });
    await p.evaluate(() => { const f = cortexa.game().flight.show, a = f.file.stretches.find((s) => s.kind === "entry"); cortexa.engine.clock.change(1, false); cortexa.engine.clock.leave(f.liftoff + a.t.at(-1) - 60); });
    await p.waitForFunction(() => cortexa.engine.flightNow?.phase === "entry", null, { timeout: 30000 });
    say("it is seen falling on its belly");
    await p.getByLabel("Leave the flight").click();
  },
  /** A real programme in its order, and one of the owner's own through its first reviews. */
  async programmes({ p, say }) {
    const at = p.locator(".programmes");
    const step = async (name) => { await at.locator(".path button").filter({ hasText: name }).first().click(); await at.locator(".form h2").filter({ hasText: name }).waitFor({ timeout: 15000 }); };
    const goal = (name) => at.locator(".form").filter({ has: p.locator("h2", { hasText: name }) });
    await p.locator(".rail button").filter({ hasText: "Programmes" }).click();
    await p.locator(".mission").filter({ hasText: "Artemis" }).first().click();
    await at.locator(".path button").nth(20).waitFor();
    await step("Artemis IV: first landing");
    await at.locator(".note.warn").filter({ hasText: "Its turn has not come" }).waitFor();
    assert.equal(await at.getByRole("button", { name: "Prepare the flight" }).count(), 0);
    say("the first landing cannot be flown before its turn, and says what comes first");
    await step("New Glenn flies again");
    await at.locator(".leg").first().waitFor();
    if (await at.getByText("Withdraw this decision").count()) {
      await at.getByRole("button", { name: "Withdraw this decision" }).click();
      await p.locator("dialog textarea").fill("The test begins again");
      await p.locator("dialog").getByRole("button", { name: "Withdraw" }).click();
    }
    await at.getByRole("button", { name: "Assess", exact: true }).waitFor({ timeout: 15000 });
    await at.getByRole("button", { name: "Prepare the flight" }).click();
    await fly(p);
    await p.getByRole("button", { name: "Watch it" }).waitFor({ timeout: 90000 });
    await p.getByRole("button", { name: /Back to the programme/ }).click();
    await at.getByRole("button", { name: "Assess", exact: true }).click();
    await at.locator(".proof h3").filter({ hasText: "Answer: accepted" }).waitFor({ timeout: 15000 });
    await at.getByRole("button", { name: "Accept and go on" }).click();
    await at.locator(".over").filter({ hasText: "flown by you" }).waitFor({ timeout: 15000 });
    if (shots) await p.screenshot({ path: `${shots}/programme.png` });
    say("flew the next real step, had it assessed and accepted it");
    await at.getByLabel("Close", { exact: true }).click();
    await p.getByRole("button", { name: "New programme" }).click();
    await p.locator("dialog input").fill(`Pathfinder ${mark}`);
    await p.getByRole("button", { name: "Begin" }).click();
    await at.locator(".form h2").filter({ hasText: "The plan" }).waitFor({ timeout: 15000 });
    await at.locator(".path button").filter({ hasText: "Concept review" }).click();
    await at.getByRole("button", { name: "Hold the review" }).click();
    await at.locator(".proof h3").filter({ hasText: "not ready" }).waitFor({ timeout: 15000 });
    say("an empty plan does not pass its first review");
    await at.locator(".path button").filter({ hasText: "The plan" }).click();
    await at.locator("textarea").first().fill("To learn whether a small craft of my own reaches its orbit and stays there for three days.");
    await choose(goal("The plan"), "It goes to", /Earth/);
    await at.getByLabel("Add a requirement").selectOption({ index: 1 });
    await at.locator(".requirement input").first().fill("500");
    await at.locator(".requirement input").first().press("Enter");
    await at.getByLabel("Add hardware").selectOption("falcon-9");
    await at.getByRole("button", { name: "Save the plan" }).click();
    for (const name of ["Concept review", "Requirements review"]) {
      await at.locator(".path button").filter({ hasText: name }).click();
      await at.locator(".form h2").filter({ hasText: name }).waitFor();
      await at.getByRole("button", { name: "Hold the review" }).click();
      await at.locator(".proof h3").filter({ hasText: "Answer: ready" }).waitFor({ timeout: 15000 });
      await at.getByRole("button", { name: "Accept and go on" }).click();
      await at.locator(".path button.yours").filter({ hasText: name }).waitFor({ timeout: 15000 });
    }
    if (shots) await p.screenshot({ path: `${shots}/own.png` });
    say("a programme of my own passes its first two reviews");
    await at.getByLabel("Close", { exact: true }).click();
  },
  async plan({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Test" }).click();
    await p.locator(".starts button").filter({ hasText: "Pressure tank" }).click();
    await p.getByRole("button", { name: "Test it" }).click();
    await p.locator(".outcome").waitFor({ timeout: 50000 });
    await p.locator(".tank figcaption").waitFor({ timeout: 10000 });
    say("burst-tested a tank");
    if (shots) await p.screenshot({ path: `${shots}/tank.png` });
    await p.locator(".rail button").filter({ hasText: "Chronicle" }).click();
    await p.getByRole("button", { name: "Write a note" }).click();
    await p.locator("dialog textarea").fill(`A quiet evening ${mark}`);
    await p.getByRole("button", { name: "Add to the chronicle" }).click();
    await p.locator(".event").filter({ hasText: `A quiet evening ${mark}` }).waitFor();
    say("the chronicle remembers");
  },
  async workshop({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Build" }).click();
    await p.getByRole("button", { name: "New design" }).click();
    await p.locator("dialog input").fill(`Tower ${mark}`);
    await p.getByRole("button", { name: "Open the workshop" }).click();
    await p.locator(".workshop").waitFor({ timeout: 15000 });
    await p.locator(".bench .size").filter({ hasText: "×" }).waitFor({ timeout: 25000 });
    await p.locator(".chips.add button").filter({ hasText: "Dome" }).click();
    await p.locator(".num input").first().fill("3");
    await p.locator(".num input").first().press("Enter");
    await p.locator(".looks button").nth(4).click();
    await p.waitForTimeout(900);
    await p.waitForFunction(() => !document.querySelector(".bench > .spin"), null, { timeout: 20000 });
    assert.equal(await p.locator(".problem").count(), 0);
    await p.getByLabel("Undo").click();
    await p.getByLabel("Redo").click();
    if (shots) await p.screenshot({ path: `${shots}/workshop.png` });
    await p.getByRole("button", { name: "Save a version" }).click();
    await p.locator("dialog").getByRole("button", { name: "Save", exact: true }).click();
    await p.locator(".toasts").filter({ hasText: "Saved as version 1" }).waitFor({ timeout: 25000 });
    await p.getByRole("tab", { name: "Versions" }).click();
    const [file] = await Promise.all([p.waitForEvent("download"), p.locator(".version a").filter({ hasText: "STEP" }).click()]);
    assert.equal(file.suggestedFilename(), `tower-${mark}-v1.step`);
    say("shaped, saved and sent out a design");
    await p.locator(".version button").filter({ hasText: "New design from this" }).click();
    await p.locator("dialog").getByRole("button", { name: "Open it" }).click();
    await p.locator(".bench .size").filter({ hasText: "×" }).waitFor({ timeout: 25000 });
    await p.getByRole("button", { name: "Save a version" }).click();
    await p.locator("dialog").getByRole("button", { name: "Save", exact: true }).click();
    await p.waitForFunction(async (n) => (await (await fetch("/api/designs")).json()).some((d) => d.name === `${n} B` && d.latest?.number === 1), `Tower ${mark}`, { timeout: 25000 });
    say("branched it into a separate design");
    await p.getByLabel("Close the workshop").click();
    await p.locator(".design").filter({ hasText: `Tower ${mark}` }).first().waitFor();
  },
  async works({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Build" }).click();
    await p.locator(".gate").click();
    await p.locator(".works .reach li").first().waitFor({ timeout: 20000 });
    const orbit = () => p.locator(".works .reach li em").first().innerText();
    const plain = await orbit();
    await p.getByRole("button", { name: "Solid", exact: true }).click();
    await p.waitForFunction((was) => document.querySelector(".works .reach li em").textContent !== was, plain, { timeout: 15000 });
    assert.ok(parseFloat(await orbit()) > parseFloat(plain), "boosters lift more");
    say(`boosters lift ${await orbit()} instead of ${plain}`);
    await p.getByRole("button", { name: "Another stage on top" }).click();
    await p.locator("section[aria-label='Stage 3']").waitFor();
    await p.getByRole("button", { name: "Take stage 3 away" }).click();
    // an engine of one's own, tried on the stand
    await p.getByRole("tab", { name: "Engines" }).click();
    await p.getByLabel("Name").fill(`Try ${mark}`);
    await p.getByRole("button", { name: "Keep as a new engine" }).click();
    await p.locator(".shelf li").filter({ hasText: `Try ${mark}` }).waitFor({ timeout: 15000 });
    await p.getByRole("button", { name: /Burn it/ }).click();
    await p.locator(".burning").waitFor({ timeout: 25000 });
    await p.locator(".works [role=status]").waitFor({ timeout: 30000 });
    say(`burnt it: ${await p.locator(".works [role=status]").innerText()}`);
    await p.getByRole("tab", { name: "Rocket" }).click();
    await p.locator(".works .rename button").click();
    await p.locator(".works .rename-field").fill(`Rocket ${mark}`);
    await p.keyboard.press("Enter");
    await p.getByRole("button", { name: "Save a version" }).click();
    await p.locator(".works header .muted").filter({ hasText: "Version 1" }).waitFor({ timeout: 40000 });
    say("saved it");
    // fly it with something that stays up there
    await p.getByRole("button", { name: "Launch it" }).click();
    const form = p.locator(".panel");
    await form.locator("h2").filter({ hasText: "Flight" }).waitFor({ timeout: 15000 });
    await choose(form, "From", /^Test pad/);
    await fly(p);
    await p.getByRole("button", { name: "Watch it" }).waitFor({ timeout: 90000 });
    await p.getByRole("button", { name: "Watch it" }).click();
    await p.waitForFunction(() => cortexa.game().flight?.ready, null, { timeout: 60000 });
    await p.evaluate(() => { const g = cortexa.game(); const e = g.flight.show.file.events.find((x) => x.kind === "boosters off"); cortexa.engine.clock.leave(g.flight.show.liftoff + e.t + 4); cortexa.engine.wake(4); });
    await p.waitForFunction(() => cortexa.engine.player.pieces.filter((x) => x.group.visible).length === 2, null, { timeout: 10000 });
    say("the boosters fell away");
    await p.getByLabel("Leave the flight").click();
    await p.locator(".panel .link").filter({ hasText: "above the Earth" }).first().click();
    await p.locator(".card .over").filter({ hasText: "In orbit around Earth" }).waitFor({ timeout: 15000 });
    await p.waitForFunction(() => cortexa.engine.fleet.near && cortexa.engine.probe.status.following, null, { timeout: 30000 });
    say("flew beside the satellite");
  },
  async industry({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Industry" }).click();
    await p.locator(".panel .link").filter({ hasText: "Rockets" }).click();
    await p.getByLabel("Whose").selectOption({ label: "China" });
    await p.locator(".entries li").filter({ hasText: "Long March 5" }).first().waitFor();
    assert.equal(await p.locator(".entries li").filter({ hasText: "Falcon 9" }).count(), 0);
    say("listed the rockets of China");
    await p.getByLabel("Whose").selectOption({ label: "Every country" });
    await p.getByLabel("Search the register").fill("falcon 9");
    await p.locator(".entries li").filter({ hasText: "Falcon 9 Block 5" }).getByRole("button").click();
    await p.locator(".card .figures div").filter({ hasText: "Lift-off mass" }).filter({ hasText: "549 t" }).waitFor();
    await p.locator(".card [role=tab]").filter({ hasText: "Sources" }).click();
    assert.ok((await p.locator(".card .sources a").count()) >= 3);
    say("read Falcon 9, its figures and its sources");
    await p.locator(".card [role=tab]").filter({ hasText: "Details" }).click();
    await p.locator(".card").getByRole("button", { name: "Compare" }).click();
    await p.getByLabel("Search the register").fill("starship v3");
    await p.getByLabel(/^Compare Starship V3/).check();
    await p.getByRole("button", { name: "Compare 2" }).click();
    await p.locator(".compare tbody tr").filter({ hasText: "Specific impulse" }).or(p.locator(".compare tbody tr").filter({ hasText: "Height" })).first().waitFor();
    if (shots) await p.screenshot({ path: `${shots}/industry.png` });
    await p.keyboard.press("Escape");
    say("compared two rockets");
    await p.getByLabel("Search the register").fill("apollo 17 landing");
    await p.getByRole("button", { name: /found in the whole register/ }).click(); // the list was still narrowed to rockets
    await p.locator(".entries li button").first().click();
    await p.getByRole("button", { name: "Go there" }).click();
    await p.waitForFunction(() => cortexa.engine.probe.status.body === "moon" && !cortexa.engine.view.travelling && Math.abs(cortexa.engine.probe.status.lat - 20.19) < 0.5, null, { timeout: 30000 });
    say("went to a place of the register on the Moon");
    // a word opens to its meaning, and Escape closes it again
    await p.getByLabel("Search the register").fill("hefei");
    await p.locator(".entries li button").first().click();
    await p.locator(".card .term").first().click();
    await p.locator(".term-card").filter({ hasText: "NASA's scale" }).waitFor();
    await p.keyboard.press("Escape");
    await p.locator(".term-card").waitFor({ state: "detached" });
    say("opened the meaning of a term");
  },
  /** The other five kinds of invention: each is calculated, tested once and shown beside real ones. */
  async kinds({ p, say }) {
    const kinds = { rover: ["Rover", "opportunity", 2], habitat: ["Habitat", "", 2], power: ["Station", "krusty", 2], plant: ["Plant", "moxie", 2], relay: ["Relay", "tgo", 1] };
    await p.locator(".rail button").filter({ hasText: "Proving" }).click();
    for (const [id, [name, model, charts]] of Object.entries(kinds)) {
      await p.getByRole("button", { name: "New invention" }).click();
      await p.getByLabel("Kind", { exact: true }).selectOption(id);
      await p.locator("dialog input").fill(`${name} ${mark}`);
      await p.locator("dialog textarea").fill("Shows that this kind of invention is calculated and tested like the others.");
      assert.equal(await p.getByLabel("Begin from").count(), model ? 1 : 0);
      if (model) assert.ok(await p.locator(`dialog option[value="${model}"]`).count());
      await p.getByRole("button", { name: "Begin", exact: true }).click();
      await p.locator(".answer .checklist li").first().waitFor({ timeout: 40000 });
      assert.ok((await p.locator(".answer .chart").count()) >= charts, `${id}: ${await p.locator(".answer .chart").count()} charts`);
      if (shots) await p.screenshot({ path: `${shots}/kind-${id}.png` });
      await p.getByRole("button", { name: "Save version 1" }).click();
      await p.locator(".path .next").filter({ hasText: "Concept review" }).waitFor();
      await p.getByRole("button", { name: "Hold the review" }).click();
      await p.locator(".proof h3").waitFor({ timeout: 60000 });
      await p.locator(".path button").filter({ hasText: "Key numbers calculated" }).click();
      await p.getByRole("button", { name: "Run the test" }).click();
      await p.locator(".proof .checklist .ok").first().waitFor({ timeout: 60000 });
      const beside = p.getByRole("tab", { name: "Beside the real ones" });
      assert.equal(await beside.count(), model ? 1 : 0);
      if (model) {
        await beside.click();
        await p.locator(".beside tbody tr").first().waitFor({ timeout: 40000 });
        if (shots) await p.screenshot({ path: `${shots}/kind-${id}-beside.png` });
      }
      await p.getByRole("tab", { name: "Published cases" }).click();
      assert.ok((await p.locator(".alone tbody tr").count()) >= 3 && (await p.locator(".alone tbody .bad").count()) === 0);
      await p.getByLabel("Close the proving ground").click();
      await p.locator(".panel .mission").filter({ hasText: `${name} ${mark}` }).filter({ hasText: "Readiness 3" }).waitFor();
      say(`${name.toLowerCase()}: calculated, tested and compared`);
    }
  },
  /** An invention from the first idea to a refused step, a failed test, a better version and a comparison with real suits. */
  async operating({ p, say }) {
    const group = (name) => p.locator(".groups .link").filter({ hasText: name }).first().click();
    const ready = () => p.locator(".answer h3").filter({ hasText: "Ready to run" }).waitFor({ timeout: 20000 });
    const run = async () => {
      await p.waitForTimeout(900); // the plan is sent when nothing has changed for a moment
      await p.getByRole("button", { name: "Run it" }).click();
      await p.locator(".form .outcome").waitFor({ timeout: 200000 });
    };
    await p.locator(".rail button").filter({ hasText: "Operate" }).click();
    await p.getByRole("button", { name: "New operation" }).click();
    await p.locator("dialog input").fill(`Base ${mark}`);
    await p.getByRole("button", { name: "Begin", exact: true }).click();
    await ready();
    if (shots) await p.screenshot({ path: `${shots}/operating-plan.png` });
    await group("Hardware");
    assert.equal(await p.locator(".operating .leg").count(), 5);
    if (shots) await p.screenshot({ path: `${shots}/operating-hardware.png` });
    say("a base of five parts is planned");
    await run();
    await p.locator(".form .outcome.good").filter({ hasText: "669 Martian days" }).waitFor();
    assert.ok((await p.locator(".form .checklist li").count()) >= 12 && (await p.locator(".form .checklist .no").count()) === 0);
    assert.ok((await p.locator(".form tbody tr").count()) >= 20);
    assert.ok((await p.locator(".part .chart").count()) >= 6);
    if (shots) await p.screenshot({ path: `${shots}/operating-year.png` });
    say("it runs through a whole year of Mars, and each single fault is tried");
    await p.getByRole("tab", { name: "How far to trust it" }).click();
    assert.ok((await p.locator(".alone tbody tr").count()) === 17 && (await p.locator(".alone tbody .bad").count()) === 0);
    await p.getByRole("tab", { name: "Plan" }).click();
    await group("Faults");
    await p.getByRole("button", { name: "Set a fault" }).click();
    await p.locator(".faults tbody tr").waitFor();
    await p.getByLabel("Take this fault away").click();
    await p.getByLabel("Number of the exercise").fill("5");
    await run();
    await p.locator(".form .note.warn").filter({ hasText: "hidden" }).waitFor();
    await p.getByRole("tab", { name: "Measured values" }).click();
    assert.ok((await p.locator(".groups .link").count()) >= 5 && (await p.locator(".form .chart").count()) >= 2);
    await p.getByRole("button", { name: "Find the cause" }).click();
    await p.locator(".answer .note").filter({ hasText: "The hidden fault was" }).waitFor({ timeout: 200000 });
    if (shots) await p.screenshot({ path: `${shots}/operating-cause.png` });
    const first = await p.locator(".answer tbody tr").first().innerText(), hidden = await p.locator(".answer .note").filter({ hasText: "The hidden fault was" }).innerText();
    assert.equal(first.split("\n")[0].trim(), hidden.replace("The hidden fault was: ", "").split(",")[0], `${first} | ${hidden}`);
    say("a hidden fault is found in the measured values");
    await p.getByLabel("Close the operation").click();
    await p.locator(".panel .mission").filter({ hasText: `Base ${mark}` }).filter({ hasText: "2 runs" }).waitFor();
    await p.locator(".rail button").filter({ hasText: "Chronicle" }).click();
    await p.locator(".event").filter({ hasText: `Base ${mark}` }).first().click();
    await p.locator(".operating").waitFor();
  },

  /** A rocket whose empty masses nobody publishes (Nova): filled, contradicted, corrected, tested in full and flown. */
  async gaps({ p, say }) {
    const shot = async (name) => { if (shots) await p.screenshot({ path: `${shots}/gaps-${name}.png` }); };
    await p.evaluate(async () => fetch(`/api/completing/nova`, { method: "PUT", headers: { "content-type": "application/json" }, body: JSON.stringify({ project_id: cortexa.game().project, values: {}, origins: {} }) }));
    await p.getByRole("button", { name: "Industry" }).click();
    await p.getByRole("button", { name: "Things with open parts" }).click();
    await p.locator(".openlist button").first().waitFor({ timeout: 20000 });
    assert.ok((await p.locator(".openlist button").count()) > 50);
    await shot("list");
    await p.locator(".openlist button").filter({ hasText: "Nova Pathfinder" }).click();
    await p.locator(".offers button").first().waitFor({ timeout: 20000 });
    assert.equal(await p.locator(".gapslot.open").count(), 2);
    assert.ok(await p.getByRole("button", { name: "Fly it" }).isDisabled());
    assert.ok((await p.locator(".worth").innerText()).includes("means little"));
    say("the open parts are gaps, each with recommendations and with what passing the test is worth");
    const first = p.locator(".gapslot").filter({ hasText: "Empty mass" });
    await first.nth(1).click(); // the first stage stands below
    await p.locator(".form .offers button").filter({ hasText: "Tanks of stainless steel" }).click();
    await p.locator(".gapslot.in").waitFor({ timeout: 15000 });
    await first.nth(0).click();
    await p.locator(".ownvalue input").fill("12000");
    await p.locator(".ownvalue input").press("Enter");
    await p.locator(".says.contradicts").waitFor({ timeout: 15000 });
    await shot("contradicted");
    assert.ok((await p.locator(".answer .offers button").innerText()).includes("less"));
    say("a part that is far too heavy is contradicted, and the page names the part that would have to change");
    await p.locator(".form .offers button").filter({ hasText: "Tanks of aluminium-lithium" }).click();
    await p.locator(".says.agrees, .says.doubtful").waitFor({ timeout: 15000 });
    await full(p, 180000);
    assert.ok((await p.locator(".says").innerText()).includes("Full test"));
    await shot("tested");
    say("the full test calculates every climb and says what agrees, not that it is right");
    await p.getByRole("button", { name: "Fly it" }).click();
    await p.locator(".panel h2").filter({ hasText: "Flight" }).waitFor({ timeout: 20000 });
    assert.ok((await p.locator(".panel").innerText()).includes("partly by you"));
    await p.getByRole("button", { name: /^(Fly|Launch|Calculate)/ }).last().click();
    await p.locator(".panel, .card").filter({ hasText: "entered by you" }).first().waitFor({ timeout: 120000 });
    await shot("flown");
    say("the completed rocket flies, and the result says which parts are the owner's");
  },

  /** A lander, a ship and a suit with open parts: filled, tested on their way or through their day, and used afterwards. */
  async parts({ p, say }) {
    const shot = async (name) => { if (shots) await p.screenshot({ path: `${shots}/parts-${name}.png` }); };
    const clean = (id) => p.evaluate(async (id) => fetch(`/api/completing/${id}`, { method: "PUT", headers: { "content-type": "application/json" }, body: JSON.stringify({ project_id: cortexa.game().project, values: {}, origins: {} }) }), id);
    for (const id of ["griffin", "axemu"]) await clean(id);
    await p.evaluate(() => cortexa.game().set({ completing: "" }));
    await p.getByRole("tab", { name: /^Landers/ }).click();
    assert.ok((await p.locator(".openlist button").count()) > 20 && (await p.locator(".alone").innerText()).includes("Left out, with the reason"));
    await shot("list");
    await p.locator(".openlist button").filter({ hasText: "Griffin" }).click();
    await p.locator(".offers button").first().waitFor({ timeout: 20000 });
    assert.equal(await p.locator(".gapslot.open").count(), 3);
    assert.ok((await p.locator(".stack-of").innerText()).includes("The way by which it is judged"));
    await p.locator(".form .offers button").filter({ hasText: "Built like Blue Ghost" }).click();
    await p.locator(".gapslot.in").first().waitFor({ timeout: 15000 });
    await p.getByRole("button", { name: /^Fill/ }).click();
    await p.locator(".says.agrees, .says.doubtful").waitFor({ timeout: 15000 });
    say("a lander is completed from what real landers have, and judged by the way it has to fly");
    await full(p, 180000);
    assert.ok((await p.locator(".answer").innerText()).includes("Braking into orbit around the Moon"));
    await shot("lander");
    say("the full test flies it to the Moon and shows who burnt what");
    await p.getByRole("button", { name: "Fly it" }).click();
    await p.locator(".stack .piece").filter({ hasText: "Griffin" }).filter({ hasText: "Entered" }).waitFor({ timeout: 20000 });
    await shot("fly");
    say("it can be chosen for a flight, marked as entered");
    await p.evaluate(() => cortexa.game().set({ mode: "programmes", open: true, launch: null, programme: { id: "moon-base", step: "griffin-1" } }));
    await p.getByRole("button", { name: /^Prepare it with your Griffin/ }).waitFor({ timeout: 20000 });
    say("the real programme offers to fly with it");
    await p.evaluate(() => cortexa.game().set({ completing: "axemu" }));
    await p.locator(".offers button").first().waitFor({ timeout: 20000 });
    await p.getByRole("button", { name: /^Fill/ }).click();
    await p.locator(".says.agrees, .says.doubtful").waitFor({ timeout: 15000 });
    await full(p, 90000);
    await shot("suit");
    await p.getByRole("button", { name: "Take it to the proving ground" }).click();
    await p.locator(".workshop.proving").filter({ hasText: "Axiom Extravehicular Mobility Unit" }).waitFor({ timeout: 20000 });
    await shot("proving");
    say("a completed suit is worn through its day and goes on to the proving ground");
  },

  /** A search over the sizes of a power station: what it may change, what it finds, and the proposal as a new version. */
  async search({ p, say }) {
    const shot = async (name) => { if (shots) await p.screenshot({ path: `${shots}/search-${name}.png` }); };
    const id = await p.evaluate(async (mark) => {
      const send = async (path, body) => (await fetch(`/api${path}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) })).json();
      const made = await send("/proving/inventions", { project_id: cortexa.game().project, kind: "power", name: `Station ${mark}s`, purpose: "Power for a small base through the year." });
      await send(`/proving/inventions/${made.id}/versions`, { message: "First" });
      return made.id;
    }, mark);
    await p.evaluate((id) => cortexa.game().set({ proving: id }), id);
    await p.getByRole("tab", { name: "Search" }).click();
    await p.locator(".may .tick").first().waitFor({ timeout: 20000 });
    assert.ok((await p.locator(".may input[type=checkbox]:checked").count()) >= 2 && (await p.locator(".weighs").count()) >= 2);
    await shot("form");
    const low = p.getByLabel("Battery: smallest");
    const was = await low.inputValue();
    await low.fill("999999999");
    assert.ok(await p.getByRole("button", { name: "Search", exact: true }).isDisabled());
    await low.fill(was);
    say("it says what a search may change and what each part weighs, and refuses limits that cross");
    await p.getByRole("button", { name: "Search", exact: true }).click();
    await p.locator(".job").waitFor({ timeout: 20000 });
    await shot("running");
    await p.locator(".form .outcome.good").waitFor({ timeout: 200000 });
    assert.ok((await p.locator(".proposal tbody tr").count()) >= 3 && (await p.locator(".holdsback li").count()) >= 1 && (await p.locator(".gains li").count()) >= 2);
    await shot("found");
    say("a lighter design that holds is found, with what holds it back and where an improvement would pay");
    await p.getByRole("button", { name: /^Take over/ }).last().click();
    await p.locator(".toasts").filter({ hasText: "in the draft" }).waitFor({ timeout: 20000 });
    await p.getByRole("button", { name: "Save version 2" }).click();
    await p.locator(".path .next").filter({ hasText: "Concept review" }).waitFor({ timeout: 20000 });
    say("the proposal becomes a version that begins at the bottom of the ladder");
  },

  async evidence({ p, say }) {
    const shot = async (name) => { if (shots) await p.screenshot({ path: `${shots}/evidence-${name}.png` }); };
    await p.locator(".rail button").filter({ hasText: "Evidence" }).click();
    await p.locator(".panel .tally").waitFor({ timeout: 30000 });
    await shot("panel");
    await p.waitForFunction(() => !document.querySelector(".panel .note"), null, { timeout: 200000 }); // flights and places are compared once after an update
    await p.locator(".panel .mission").filter({ hasText: "Comparisons with reality" }).click();
    await p.locator(".cases tbody tr").first().waitFor();
    const count = await p.locator(".cases tbody tr").count();
    assert.ok(count >= 90, `only ${count} comparisons`);
    assert.equal(await p.locator(".band .out").count(), 6); // docs/PROJECT_STATE.md names them, and beside each stands why
    assert.equal(await p.locator(".cases small").filter({ hasText: "Not met" }).count(), 6);
    await shot("cases");
    await p.locator(".groups .link").filter({ hasText: "The three worlds" }).click();
    assert.ok((await p.locator(".cases tbody tr").count()) >= 18);
    say("every published case is shown with what is calculated, and the six that do not agree say why");
    await p.getByRole("tab", { name: "How far to trust each calculation" }).click();
    await p.locator(".groups .link").filter({ hasText: "Suits, Mars" }).click();
    assert.equal(await p.locator(".factors li").count(), 5);
    await p.locator(".factors li").filter({ hasText: "Nobody has worn a suit on Mars" }).waitFor();
    await shot("trust");
    await p.getByRole("tab", { name: "What has no comparison" }).click();
    assert.ok((await p.locator(".plainlist li").count()) >= 8);
    say("it says what nobody can check");
    await p.getByLabel("Close the evidence").click();
    // a design, its ranges, and a file for others
    const id = await p.evaluate(async (mark) => {
      const send = async (path, body, method = "POST") => (await fetch(`/api${path}`, { method, headers: { "content-type": "application/json" }, body: JSON.stringify(body) })).json();
      const made = await send("/proving/inventions", { project_id: cortexa.game().project, kind: "plant", name: `Plant ${mark}e`, purpose: "Oxygen from the air of Mars for a small crew." });
      const saved = await send(`/proving/inventions/${made.id}/versions`, { message: "First" });
      await send(`/proving/versions/${saved.versions[0].id}/reviews`, { review: "review-mcr" });
      await send(`/proving/versions/${saved.versions[0].id}/tests`, { step: "numbers" });
      return made.id;
    }, mark);
    await p.evaluate((id) => cortexa.game().set({ proving: id }), id);
    await p.getByRole("tab", { name: "How sure" }).click();
    await p.locator(".uncertain label").first().waitFor();
    await p.locator(".uncertain label").filter({ hasText: "Electricity given to the plant" }).locator("input").fill("15");
    await p.getByRole("button", { name: "Calculate the ranges" }).click();
    await p.locator(".ranged tbody tr").first().waitFor({ timeout: 90000 });
    await p.locator(".form .outcome").filter({ hasText: "combinations" }).waitFor();
    assert.ok((await p.locator(".swings li").count()) >= 1);
    await shot("ranges");
    say("ranges show in how many combinations a design holds, and which value matters most");
    await p.getByRole("button", { name: "How far to trust it" }).click();
    assert.equal(await p.locator(".factors li").count(), 11);
    const [file] = await Promise.all([p.waitForEvent("download", { timeout: 90000 }), p.getByRole("button", { name: "File for others" }).click()]);
    const path = await file.path();
    assert.match(file.suggestedFilename(), /^plant-.*\.zip$/);
    say("a file for others is made");
    await p.getByLabel("Close the proving ground").click();
    await p.locator(".panel .mission").filter({ hasText: "Check a file" }).click();
    await p.locator("input[type=file]").setInputFiles({ name: "given.zip", mimeType: "application/zip", buffer: require("node:fs").readFileSync(path) });
    await p.locator(".outcome.good").filter({ hasText: "came out the same" }).waitFor({ timeout: 90000 });
    assert.ok((await p.locator(".plainlist li").count()) >= 3);
    await shot("check");
    await p.locator("input[type=file]").setInputFiles({ name: "other.zip", mimeType: "application/zip", buffer: Buffer.from("something else") });
    await p.locator(".toasts").filter({ hasText: "not a file that Cortexa has exported" }).waitFor({ timeout: 20000 });
    say("the file is calculated again from its own content, and a foreign one is refused");
  },

  async proving({ p, say }) {
    const set = async (name, value) => { await p.getByLabel(name, { exact: true }).fill(String(value)); };
    const group = (name) => p.locator(".groups .link").filter({ hasText: name }).click();
    const quiet = () => p.waitForFunction(() => document.querySelector(".answer")?.getAttribute("aria-busy") === "false", null, { timeout: 40000 });
    const settled = async () => { await p.waitForTimeout(700); await quiet(); };
    const step = (name) => p.locator(".path button").filter({ hasText: name }).click();
    const run = async (say) => { await p.getByRole("button", { name: say }).click(); await p.locator(".proof h3").waitFor({ timeout: 60000 }); };
    await p.locator(".rail button").filter({ hasText: "Proving" }).click();
    await p.getByRole("button", { name: "New invention" }).click();
    await p.locator("dialog input").fill(`Suit ${mark}`);
    await p.getByLabel("Kind", { exact: true }).selectOption("suit");
    await p.locator("dialog textarea").fill("A suit for a working day at Jezero.");
    await p.getByRole("button", { name: "Begin", exact: true }).click();
    await p.locator(".answer .checklist li").first().waitFor({ timeout: 40000 });
    assert.ok((await p.locator(".answer .chart").count()) === 2);
    assert.ok((await p.locator(".answer .note").filter({ hasText: "breaking strength" }).count()) === 1);
    say("an idea is calculated at once, and says what is not known");
    await p.getByRole("button", { name: "Worst cases" }).click();
    await p.locator(".answer .chip").nth(1).waitFor({ timeout: 40000 });
    await quiet();
    await p.locator(".answer .outcome.bad").filter({ hasText: "cold" }).waitFor();
    if (shots) await p.screenshot({ path: `${shots}/proving-design.png` });
    say("foil fails in the cold air of Mars, with the reason");
    await group("Oxygen");
    await set("Oxygen carried", 99);
    await p.locator(".prow .bad").waitFor();
    await set("Oxygen carried", 1.1);
    await group("Pressure garment");
    await set("Breaking strength of the pressure fabric", 1750);
    await settled();
    assert.equal(await p.locator(".groups .warn").count(), 0);
    say("values are entered; an impossible one is refused");
    await p.getByLabel("Remark for the version").fill("Foil");
    await p.getByRole("button", { name: "Save version 1" }).click();
    await p.locator(".path .next").filter({ hasText: "Concept review" }).waitFor();
    await step("At the place itself");
    await p.locator(".form .note").filter({ hasText: "cannot be skipped" }).waitFor();
    assert.equal(await p.getByRole("button", { name: "Run the test" }).count(), 0);
    say("a step cannot be skipped");
    // the better suit
    await p.getByRole("tab", { name: "Design" }).click();
    await group("Insulation and cover");
    await p.getByLabel("Insulation", { exact: true }).selectOption("fibre");
    await set("Thickness of the insulation", 10);
    await group("Cooling and heating");
    await set("Heater", 100);
    await settled();
    await p.locator(".answer .outcome").first().waitFor();
    await p.getByRole("button", { name: "Save version 2" }).click();
    await p.locator(".path .next").filter({ hasText: "Concept review" }).waitFor();
    await run("Hold the review");
    await step("Key numbers calculated");
    await run("Run the test");
    await p.locator(".proof .checklist .ok").first().waitFor();
    await step("Requirements review");
    await run("Hold the review");
    await step("Parts in the laboratory");
    await run("Run the test");
    if (shots) await p.screenshot({ path: `${shots}/proving-path.png` });
    assert.equal(await p.locator(".path .done").count(), 6);
    say("a new version starts from the beginning and climbs four levels");
    await p.getByRole("tab", { name: "Beside the real ones" }).click();
    await p.locator(".beside tbody tr").first().waitFor({ timeout: 40000 });
    assert.equal(await p.locator(".beside thead th").count(), 5);
    if (shots) await p.screenshot({ path: `${shots}/proving-beside.png` });
    say("it stands beside three real suits");
    await p.getByRole("tab", { name: "Published cases" }).click();
    assert.ok((await p.locator(".alone tbody tr").count()) >= 10 && (await p.locator(".alone tbody .bad").count()) === 0);
    await p.getByLabel("Close the proving ground").click();
    await p.locator(".panel .mission").filter({ hasText: `Suit ${mark}` }).filter({ hasText: "Readiness 4" }).waitFor();
    await p.locator(".rail button").filter({ hasText: "Chronicle" }).click();
    await p.locator(".event").filter({ hasText: "saved as version 2" }).first().waitFor();
    say("the list and the chronicle know of it");
  },
  async settings({ p, say }) {
    await p.getByLabel("Settings").click();
    await p.locator(".switch").nth(1).locator("input").uncheck();
    assert.equal(await p.evaluate(() => cortexa.engine.settings.labels), false);
    await p.locator(".switch").nth(1).locator("input").check();
    await p.getByRole("button", { name: "Make the speed report" }).click();
    await p.locator("pre.report").waitFor({ timeout: 40000 });
    assert.match(await p.locator("pre.report").innerText(), /pictures a second/);
    say("the speed report stands on the first page");
    await p.getByRole("button", { name: "Full", exact: true }).click();
    assert.equal(await p.evaluate(() => cortexa.engine.qualityId), "full");
    await p.getByRole("button", { name: "Automatic", exact: true }).click();
    await p.getByText("Cortexa measured this computer and draws").waitFor({ timeout: 60000 });
    assert.equal(await p.evaluate(() => cortexa.engine.qualityId), "low"); // no graphics chip here
    say("the picture quality is measured, or chosen by hand");
    await p.locator(".settings nav button").filter({ hasText: "This computer" }).click();
    await p.locator(".machine dt").filter({ hasText: "Processors" }).waitFor();
    await p.locator(".plainlist li").filter({ hasText: "not “Full”" }).waitFor();
    await p.locator("summary").filter({ hasText: "Places on the Moon" }).click();
    const survey = p.locator(".survey").filter({ hasText: "Malapert massif, foot" });
    if (!(await survey.getByRole("button", { name: "Remove" }).count())) await survey.getByRole("button", { name: "Fetch" }).click();
    await survey.getByRole("button", { name: "Remove" }).click({ timeout: 90000 });
    await p.getByRole("button", { name: "Remove it" }).click();
    await survey.getByRole("button", { name: "Fetch" }).waitFor({ timeout: 15000 });
    say("a survey was fetched whole and removed again");
    await p.getByRole("button", { name: "Storage and copies" }).click();
    await p.locator(".bars dt").first().waitFor({ timeout: 15000 });
    await p.getByRole("button", { name: "Prove that a copy works" }).click();
    await p.locator(".settings .good").waitFor({ timeout: 30000 });
    say("a copy was made and proved");
    for (const page of ["Portable drive", "Projects", "Sources and licences", "Checks", "Controls"]) {
      await p.locator(".settings nav button").filter({ hasText: page }).click();
      await p.waitForTimeout(350);
    }
    await p.locator(".settings nav button").filter({ hasText: "Checks" }).click();
    assert.equal(await p.locator(".checks .bad").count(), 0);
    await p.keyboard.press("Escape");
    await p.getByLabel("Take a picture").click();
    // a careful picture can be stopped, and leaves everything as it was
    await p.getByRole("button", { name: "Screen", exact: true }).click();
    await p.getByRole("button", { name: "Careful" }).click();
    await p.getByRole("button", { name: "Take the picture" }).click();
    await p.locator(".photobar progress").waitFor();
    await p.getByRole("button", { name: "Stop", exact: true }).click();
    await p.getByRole("button", { name: "Quick" }).click({ timeout: 60000 });
    const [shot] = await Promise.all([p.waitForEvent("download", { timeout: 40000 }), p.getByRole("button", { name: "Take the picture" }).click()]);
    assert.match(shot.suggestedFilename(), /^Cortexa .*\.png$/);
    say("took a picture");
  },
  /** A base that grows, gathers dust, wears out and is repaired, beside what NASA asks of its own (D-125). */
  async growth({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Operate" }).click();
    await p.getByRole("button", { name: "New operation" }).click();
    await p.locator("dialog input").fill(`Phases ${mark}`);
    await p.locator("dialog select").selectOption("moon-phases");
    await p.getByRole("button", { name: "Begin", exact: true }).click();
    await p.locator(".answer h3").filter({ hasText: "Ready to run" }).waitFor({ timeout: 20000 });
    await p.locator(".groups .link").filter({ hasText: "Building up" }).click();
    assert.equal(await p.locator("#f-volts").inputValue(), "240");
    assert.ok(await p.locator("#f-each").isVisible() && await p.locator("#f-moves_kg").isVisible());
    if (shots) await p.screenshot({ path: `${shots}/growth-plan.png` });
    say("the plan says when things arrive, how they are moved, cleaned and repaired");
    await p.waitForTimeout(900);
    await p.getByRole("button", { name: "Run it" }).click();
    await p.locator(".form .outcome").waitFor({ timeout: 250000 });
    assert.equal(await p.locator("table.measures tbody tr").count(), 13);
    const log = await p.locator(".daylog").innerText();
    assert.match(log, /in place and at work/); assert.match(log, /fails/); assert.match(log, /People arrive/); assert.match(log, /The people leave/);
    assert.ok(!(await p.locator(".proving, .operating").first().innerText()).includes("seed"));
    if (shots) await p.screenshot({ path: `${shots}/growth-run.png` });
    say("four years run, things fail and are repaired, and NASA's thirteen measures stand beside it");
  },
  /** The laboratory: a machine that existed, the impossible refused, a machine from an empty bench, built and tried (D-126). */
  async laboratory({ p, say }) {
    const begin = async (name, from) => {
      if (!await p.getByRole("button", { name: "New machine" }).count()) await p.locator(".rail button").filter({ hasText: "Laboratory" }).click();
      await p.getByRole("button", { name: "New machine" }).click();
      await p.locator("dialog select").selectOption(from);
      await p.locator("dialog input").fill(name);
      await p.getByRole("button", { name: "Begin", exact: true }).click();
      await p.locator(".laboratory .outcome").waitFor({ timeout: 30000 });
    };
    await begin(`Nuclear ${mark}`, "nerva");
    assert.match(await p.locator(".laboratory .outcome").innerText(), /Does what it is for/);
    assert.ok(await p.locator(".flows .flow").count() >= 3);
    if (shots) await p.screenshot({ path: `${shots}/lab-nerva.png` });
    await p.locator(".groups .link").filter({ hasText: "Nozzle" }).click();
    await p.locator("#v-share").fill("130");
    await p.locator(".laboratory .said.bad").filter({ hasText: "impossible" }).waitFor({ timeout: 10000 });
    say("the nuclear rocket is joined from blocks; a nozzle better than nature allows is refused with its reason");
    await p.locator("#v-share").fill("98");
    await p.locator(".laboratory .outcome").filter({ hasText: "Does what it is for" }).waitFor({ timeout: 10000 });
    await p.locator(".tabs button").filter({ hasText: "How far to trust it" }).click();
    assert.equal(await p.locator(".alone tbody tr").count(), 12);
    await p.getByRole("button", { name: "Close the machine" }).click();
    await begin(`Own ${mark}`, "empty");
    await p.getByLabel("Add a store").selectOption("bus");
    await p.getByLabel("Add a store").selectOption("body");
    await p.locator(".chosen input").first().fill("Sleeping rover");
    await p.getByLabel("Add a process").selectOption("cells");
    await p.getByLabel("Add a process").selectOption("heater");
    await p.locator("#v-watt").fill("40");
    await p.getByLabel("Add a process").selectOption("radiate");
    await p.locator(".groups .link").filter({ hasText: "What it is for" }).click();
    await p.getByRole("button", { name: "Add a goal" }).click();
    await p.locator(".goalrow select").first().selectOption({ index: 1 });
    await p.getByLabel("Goal", { exact: true }).fill("150");
    await p.locator(".laboratory .checklist li").filter({ hasText: "Sleeping rover: warmth at least 150 K" }).waitFor({ timeout: 10000 });
    if (shots) await p.screenshot({ path: `${shots}/lab-own.png` });
    say("a machine of its own from an empty bench: five blocks, a goal, and what it does");
    await p.locator(".tabs button").filter({ hasText: "Built" }).click();
    await p.getByRole("button", { name: "I expect it to work" }).click();
    await p.getByRole("button", { name: "Build it and try it" }).click();
    await p.locator(".testone .outcome").waitFor({ timeout: 30000 });
    if (shots) await p.screenshot({ path: `${shots}/lab-built.png` });
    await p.getByRole("button", { name: "Close the machine" }).click();
    say("it was built, tried and filed");
  },
  /** The second mind before a machine and before an invention (D-127). */
  async mind({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Laboratory" }).click();
    await p.getByRole("button", { name: "New machine" }).click();
    await p.locator("dialog select").selectOption("rock");
    await p.locator("dialog input").fill(`Night ${mark}`);
    await p.getByRole("button", { name: "Begin", exact: true }).click();
    await p.locator(".groups .link").filter({ hasText: /^Mirrors/ }).click();
    await p.getByRole("button", { name: "Take away" }).click();
    await p.locator(".laboratory .outcome").filter({ hasText: "Not reached" }).waitFor({ timeout: 10000 });
    await p.locator(".tabs button").filter({ hasText: "Second mind" }).click();
    await p.getByRole("button", { name: "Think about this machine" }).click();
    await p.locator(".proposal").first().waitFor({ timeout: 280000 });
    assert.ok(await p.locator(".proposal").count() >= 3);
    assert.match(await p.locator(".proposal").first().innerText(), /Reaches every goal/);
    assert.match(await p.locator(".mind").innerText(), /Test this first/);
    if (shots) await p.screenshot({ path: `${shots}/mind-machine.png` });
    say("a machine without its mirrors is read, and principles that mend it are proposed, each calculated");
    await p.locator(".proposal").first().getByRole("button", { name: "As a new machine" }).click();
    await p.locator(".laboratory .outcome").filter({ hasText: "Does what it is for" }).waitFor({ timeout: 20000 });
    await p.getByRole("button", { name: "Close the machine" }).click();
    say("a proposal became a machine of its own");
    await p.locator(".rail button").filter({ hasText: "Proving" }).click();
    await p.getByRole("button", { name: "New invention" }).click();
    await p.locator("dialog select").first().selectOption("rover");
    await p.locator("dialog input").first().fill(`Read ${mark}`);
    await p.getByRole("button", { name: "Begin", exact: true }).click();
    await p.getByRole("button", { name: /Save/ }).first().click();
    await p.locator(".tabs button[aria-selected=true]").filter({ hasText: "Tests and reviews" }).waitFor({ timeout: 20000 });
    await p.locator(".tabs button").filter({ hasText: "Second mind" }).click();
    await p.getByRole("button", { name: "Think about this version" }).click();
    await p.locator(".mind h3").filter({ hasText: "What decides it" }).waitFor({ timeout: 120000 });
    if (shots) await p.screenshot({ path: `${shots}/mind-invention.png` });
    say("a rover is read as well: what decides each check, and what to test first");
  },
  /** From an empty sheet of NASA to a machine that nobody has drawn, and what it weighs (D-130). */
  async invent({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Laboratory" }).click();
    await p.getByRole("button", { name: "New machine" }).click();
    await p.locator("dialog select").selectOption("night-120");
    assert.match(await p.locator("dialog").innerText(), /TG-0301/);
    await p.locator("dialog input").fill(`Dark ${mark}`);
    await p.getByRole("button", { name: "Begin", exact: true }).click();
    await p.locator(".laboratory .outcome").filter({ hasText: "Not reached" }).waitFor({ timeout: 10000 });
    await p.locator(".tabs button").filter({ hasText: "Second mind" }).click();
    await p.getByRole("button", { name: "Invent from the goal" }).click();
    await p.locator(".proposal").first().waitFor({ timeout: 270000 });
    const best = await p.locator(".proposal").first().innerText();
    assert.match(best, /Reaches every goal/);
    assert.match(best, /It would weigh about/);
    await p.locator(".proposal details summary").first().click();
    if (shots) await p.screenshot({ path: `${shots}/invent.png` });
    await p.locator(".proposal").first().getByRole("button", { name: "As a new machine" }).click();
    await p.locator(".laboratory .outcome").filter({ hasText: "Does what it is for" }).waitFor({ timeout: 20000 });
    await p.locator(".weight summary").click();
    assert.ok(await p.locator(".weight tbody tr").count() >= 4);
    if (shots) await p.screenshot({ path: `${shots}/invent-weight.png` });
    say("from a goal alone the second mind has built a machine, and says what it weighs");
  },
  /** Talking: without a language model the page offers one; with one it answers, and each figure has its source (D-131). */
  async talk({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Laboratory" }).click();
    await p.getByRole("button", { name: "Talk to the second mind" }).click();
    await p.locator(".talking").waitFor();
    await p.locator(".talking .packs, .talking .saying").first().waitFor({ timeout: 15000 });
    if (!(await p.locator(".talking .saying").count())) {
      assert.equal(await p.locator(".talking .packs article").count(), 2);
      if (shots) await p.screenshot({ path: `${shots}/talk-packs.png` });
      say("without a language model the page says what one needs, and offers two");
      return;
    }
    await p.getByLabel("Say something").fill("How much can Falcon 9 carry to low Earth orbit?");
    await p.getByRole("button", { name: "Send" }).click();
    await p.locator(".turn.mind").first().waitFor({ timeout: 240000 });
    assert.ok(await p.locator(".turn.mind .figure").count() >= 1);
    await p.locator(".turn.mind details summary").first().click();
    if (shots) await p.screenshot({ path: `${shots}/talk.png` });
    say(`it answered: ${(await p.locator(".turn.mind p").first().innerText()).slice(0, 160)}`);
  },
  /** Four people go to Mars and come home, or do not (D-128). */
  async expedition({ p, say }) {
    await p.locator(".rail button").filter({ hasText: "Operate" }).click();
    await p.getByRole("button", { name: "New expedition" }).click();
    await p.locator("dialog input").fill(`Mars ${mark}`);
    await p.getByRole("button", { name: "Begin", exact: true }).click();
    await p.getByRole("button", { name: "Calculate it" }).click();
    await p.locator(".expedition .outcome").waitFor({ timeout: 90000 });
    assert.match(await p.locator(".expedition .outcome").innerText(), /Holds\. 1020 days/);
    assert.ok(await p.locator(".expedition .checklist li").count() >= 12);
    if (shots) await p.screenshot({ path: `${shots}/expedition-plan.png` });
    await p.locator(".groups .link").filter({ hasText: "The way" }).click();
    await p.getByRole("button", { name: "Take these days" }).waitFor();
    if (shots) await p.screenshot({ path: `${shots}/expedition-way.png` });
    say("the plan is calculated, and what each day of departure costs stands beside it");
    await p.locator(".tabs button").filter({ hasText: "How far to trust it" }).click();
    assert.ok(await p.locator(".alone tbody tr").count() >= 26);
    await p.locator(".tabs button").filter({ hasText: "What is possible" }).click();
    await p.locator(".possible .lead").waitFor();
    assert.match(await p.locator(".possible .lead").innerText(), /600 mSv/);
    assert.ok(await p.locator(".possible .ways tbody tr").count() >= 4);
    if (shots) await p.screenshot({ path: `${shots}/expedition-possible.png` });
    await p.locator(".possible .ways tbody tr").nth(1).getByRole("button", { name: "Take these days" }).click();
    await p.getByRole("button", { name: "Calculate it" }).click();
    await p.locator(".note").filter({ hasText: "The plan has changed" }).waitFor({ state: "detached", timeout: 90000 });
    say("millions of journeys were gone through, and the days of one of them taken into the plan");
    await p.locator(".tabs button").filter({ hasText: "Send them" }).click();
    await p.getByRole("button", { name: "I expect them home" }).click();
    await p.locator(".alone").getByRole("button", { name: "Send them" }).click();
    await p.locator(".testone .outcome").waitFor({ timeout: 90000 });
    assert.ok(await p.locator(".testone .daylog li").count() >= 2);
    if (shots) await p.screenshot({ path: `${shots}/expedition-sent.png` });
    await p.getByRole("button", { name: "Close the expedition" }).click();
    say("they were sent, and the page says what was true and how it went");
  },
  /** The unknown: measure a place, build an invention, say what is expected, use it, read the surprises (D-124). */
  async unknown({ p, say }) {
    const panel = p.locator(".panel");
    await p.locator(".rail button").filter({ hasText: "Unknown" }).click();
    await panel.locator(".questions li").first().waitFor({ timeout: 30000 });
    assert.ok(await panel.locator(".questions li").count() >= 9);
    if (shots) await p.screenshot({ path: `${shots}/unknown-measure.png` });
    await panel.locator("label.tick").filter({ hasText: "Cone and vane" }).locator("input").check();
    await panel.locator("label.tick").filter({ hasText: "Single wheel" }).locator("input").check();
    await panel.getByRole("button", { name: /^Survey / }).click();
    await panel.locator("details.branches summary").filter({ hasText: "readings on" }).first().waitFor({ timeout: 20000 });
    await p.evaluate(async () => { const y = await fetch("/api/yard").then((r) => r.json()); await fetch("/api/yard/day", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ to: Math.ceil(y.day) + 2 }) }); });
    await panel.locator(".questions li").filter({ hasText: "Inner friction" }).getByText(/after 1 measurement|after \d+ measurements/).waitFor({ timeout: 30000 });
    say("a survey takes its days, and then the ground is known better");
    const project = await p.evaluate(() => cortexa.game().project);
    await p.evaluate(async (project_id) => {
      const send = (u, b) => fetch("/api" + u, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(b) }).then((r) => r.json());
      const i = await send("/proving/inventions", { project_id, kind: "rover", name: "Ground finder", purpose: "to see what the ground does" });
      await send(`/proving/inventions/${i.id}/versions`, { message: "first" });
      cortexa.game().set({ proving: i.id });
    }, project);
    await p.locator(".proving nav.tabs button").filter({ hasText: "Tests and reviews" }).click({ timeout: 20000 });
    await p.locator(".proving header").getByRole("button", { name: "Build it" }).click();
    const box = p.locator("dialog[open]");
    await box.getByRole("button", { name: /^Use it at/ }).waitFor({ timeout: 60000 });
    if (shots) await p.screenshot({ path: `${shots}/unknown-built.png` });
    assert.ok(await box.getByRole("button", { name: /^Use it at/ }).isDisabled(), "it can be used without saying what is expected");
    await box.locator("details.branches summary").first().click();
    assert.ok(await box.getByRole("button", { name: /Measure on the test stand/ }).first().isVisible());
    await box.getByRole("button", { name: "It will hold" }).click();
    await box.getByLabel("Why do you think so?").fill("the ground was measured");
    await box.getByRole("button", { name: /^Use it at/ }).click();
    await p.locator("dialog[open]").getByText(/You were (right|wrong)/).waitFor({ timeout: 60000 });
    const text = await p.locator("dialog[open]").innerText();
    assert.match(text, /You were (right|wrong)/); assert.match(text, /the ground was measured/);
    if (shots) await p.screenshot({ path: `${shots}/unknown-used.png` });
    await p.locator("dialog[open]").getByLabel("Close").click();
    say("a built rover is used, and its record says what was expected and what came");
    await panel.getByRole("button", { name: "Real surprises" }).click();
    assert.equal(await panel.locator("section.surprise").count(), 3);
    if (shots) await p.screenshot({ path: `${shots}/unknown-real.png` });
    say("three real surprises stand beside it, before and after");
  },
  /** What the owner has entered, chosen or is watching is never lost (D-123). */
  async kept({ p, say }) {
    const panel = p.locator(".panel");
    const form = (launch) => p.evaluate((l) => cortexa.game().set({ mode: "test", open: true, testId: null, launch: l }), launch);
    await form({ rocket: "falcon-9" });
    await panel.locator("details.care summary").click();
    await panel.locator("details.care label.tick input").first().check();
    await panel.locator("details.care label.tick").filter({ hasText: "Large set of instruments" }).locator("input").check();
    await panel.getByRole("button", { name: "Calculate beforehand" }).click();
    await p.getByRole("button", { name: "Calculating the flight" }).waitFor({ timeout: 15000 });
    // meanwhile the owner begins another flight
    await form({ rocket: "electron" });
    await panel.locator("label.field").filter({ hasText: /^Which/ }).locator("select").first().waitFor();
    const mark = await p.evaluate(() => { const e = document.querySelector(".panel h2"); e.dataset.mine = "1"; return !!e; });
    assert.ok(mark);
    const show = p.locator(".toast").getByRole("button", { name: "Show the result" });
    await show.waitFor({ timeout: 90000 });
    assert.equal(await p.locator(".panel h2[data-mine]").count(), 1, "the form was thrown away");
    say("a calculation that ends does not touch the form the owner is filling in");
    await show.click();
    const id = await p.evaluate(() => cortexa.game().testId);
    await panel.locator(".outcome").waitFor({ timeout: 15000 });
    await panel.getByRole("button", { name: /^Change something/ }).click();
    await panel.locator("details.care summary").click();
    assert.ok(await panel.locator("details.care label.tick input").first().isChecked() && await panel.locator("details.care label.tick").filter({ hasText: "Large set of instruments" }).locator("input").isChecked(), "the tests were dropped");
    say("the chosen tests and instruments stay when a flight is changed");
    // a booster belongs to its rocket
    const which = panel.locator("label.field").filter({ hasText: /^Which/ }).locator("select").first();
    const booster = panel.locator("label.field").filter({ hasText: /^Booster/ }).locator("select").first();
    await booster.waitFor({ timeout: 15000 });
    const one = await booster.evaluate((e) => [...e.options].find((o) => o.value.startsWith("real:"))?.value);
    await booster.selectOption(one);
    await which.selectOption("register:new-glenn");
    await p.waitForTimeout(1500);
    await which.selectOption("register:falcon-9");
    await booster.waitFor({ timeout: 15000 });
    assert.equal(await booster.inputValue(), "", "the booster of the rocket before was still chosen");
    say("what was chosen for another rocket falls away");
    // watching: the view, the pace and the silence
    await p.evaluate((testId) => cortexa.game().set({ launch: null, testId }), id);
    await p.getByRole("button", { name: "Watch it" }).click({ timeout: 30000 });
    await p.waitForFunction(() => cortexa.game().flight?.ready && (cortexa.engine.speaker.heard?.db ?? 0) > 100, null, { timeout: 120000 });
    await p.locator(".flight").getByRole("button", { name: "The pad" }).click();
    await p.evaluate(() => cortexa.game().set({ photo: true }));
    await p.waitForTimeout(700);
    await p.evaluate(() => cortexa.game().set({ photo: false }));
    assert.equal(await p.locator(".flight").getByRole("button", { name: "The pad" }).getAttribute("aria-pressed"), "true");
    assert.equal(await p.evaluate(() => cortexa.engine.view.follow), null, "the camera jumped away from the pad");
    await p.evaluate(() => cortexa.game().set({ book: "comparisons" })); // the evidence book lies over the world
    await p.waitForFunction(() => cortexa.engine.speaker.heard === null, null, { timeout: 10000 });
    await p.evaluate(() => cortexa.game().set({ book: null }));
    await p.getByLabel("Leave the flight").click();
    say("the view stays after a picture, and nothing roars behind another window");
    await p.locator(".search input").focus();
    const pose = await p.evaluate(() => JSON.stringify(cortexa.engine.view.pose.body));
    await p.locator(".search input").fill("Jezero"); await p.locator(".found button").first().waitFor(); await p.locator(".search input").fill("");
    await p.keyboard.press("Enter"); await p.waitForTimeout(800);
    assert.equal(await p.evaluate(() => JSON.stringify(cortexa.engine.view.pose.body)), pose);
    say("Enter in an empty search goes nowhere");
  },
  /** What a careful reviewer broke once: haste, interruptions, a server that goes away. */
  async limits({ p, say }) {
    const still = () => p.waitForFunction(() => !cortexa.engine.view.travelling, null, { timeout: 30000 });
    const body = () => p.evaluate(() => cortexa.engine.view.pose.body);
    await p.evaluate(async () => { const s = cortexa.engine.sunlit("earth"); await cortexa.engine.view.go({ body: "earth", lat: s.lat, lon: s.lon, range: 3e6 }, 0.3); });
    await p.evaluate(() => { const v = cortexa.engine.view; void v.go({ body: "mars" }); setTimeout(() => v.stop(), 500); });
    await p.waitForTimeout(4500);
    assert.equal(await body(), "earth");
    await p.evaluate(() => { const v = cortexa.engine.view; void v.go({ body: "mars" }); setTimeout(() => void v.go({ body: "moon" }), 600); });
    await p.waitForTimeout(1500);
    await still();
    assert.equal(await body(), "moon");
    say("a journey that is stopped or replaced does not arrive later");
    // a model given up while it loads must not appear afterwards
    const site = await p.evaluate(async () => (await (await fetch("/api/holdings")).json()).places.find((s) => s.body === "earth").id);
    await p.evaluate((id) => cortexa.game().set({ mode: "build", open: true, siteId: id, selection: null }), site);
    const place = async () => {
      await p.locator(".tiles button").filter({ hasText: "Habitat" }).click();
      await p.getByRole("button", { name: "Place it" }).click();
    };
    await p.route("**/preview", async (r) => { await new Promise((d) => setTimeout(d, 1500)); await r.continue(); }, { times: 2 });
    await place();
    await p.waitForTimeout(300);
    await p.evaluate(() => cortexa.engine.endPlacing());
    await p.keyboard.press("Escape");
    await p.waitForTimeout(3500);
    if (await p.evaluate(() => !!cortexa.game().making)) await p.keyboard.press("Escape");
    assert.equal(await p.evaluate(() => cortexa.engine.placing), null);
    say("placing can be given up at any moment");
    // the server goes away and comes back
    let asked = 0;
    await p.route("**/api/ephemeris**", (r) => { asked++; void r.abort(); });
    await p.evaluate(() => { cortexa.engine.clock.leave(8.6e8); cortexa.engine.wake(); });
    await p.waitForTimeout(6000);
    assert.ok(asked >= 1 && asked <= 4, `asked ${asked} times`);
    await p.unroute("**/api/ephemeris**");
    await p.waitForFunction(() => cortexa.engine.window.end > 8.6e8 && cortexa.engine.window.start < 8.61e8, null, { timeout: 12000 });
    say("a server that goes away is asked calmly, and all returns with it");
    await p.evaluate(async () => { const e = cortexa.engine; e.clock.back(); e.clock.change(1, true); await e.view.go({ body: "mars", lat: 10, lon: 10, range: 9e6 }, 0.5); });
    await p.waitForTimeout(8000);
    const drawn = await p.evaluate(async () => { const e = cortexa.engine; let n = 0; const paint = e.paint.bind(e); e.paint = (t) => { n++; paint(t); }; await new Promise((d) => setTimeout(d, 4000)); return n; });
    assert.ok(drawn <= 14, `${drawn} pictures in four quiet seconds`);
    say("the picture rests when nothing moves");
  },
};

(async () => {
  const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  let failed = 0;
  for (const [name, play] of Object.entries(parts)) {
    if (only && only !== name) continue;
    const context = await browser.newContext({ viewport: { width: 1200, height: 700 }, acceptDownloads: true });
    const p = await context.newPage();
    const faults = [];
    p.on("pageerror", (e) => faults.push(e.message));
    p.on("response", (r) => r.status() >= 500 && faults.push(`${r.status()} ${r.url()}`));
    p.on("console", (m) => m.type() === "error" && !/Failed to load resource/.test(m.text()) && faults.push(m.text().slice(0, 300)));
    try {
      await p.goto(url);
      await p.waitForFunction(() => window.cortexa?.engine.probe.status, null, { timeout: 30000 });
      await p.evaluate(() => { cortexa.engine.settings.autoQuality = false; cortexa.engine.setQuality("low"); });
      const later = p.getByRole("button", { name: "Look around on my own" });
      if (await later.isVisible().catch(() => false)) await later.click();
      await p.evaluate(async () => { // a place of one's own to work from
        const held = await (await fetch("/api/holdings")).json();
        if (!held.places.some((s) => s.name === "Test pad")) await fetch("/api/sites", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ project_id: cortexa.game().project, name: "Test pad", body: "earth", latitude: 28.6083, longitude: -80.6041 }) });
      });
      await p.reload();
      await p.waitForFunction(() => window.cortexa?.engine.probe.status && cortexa.game().resumed, null, { timeout: 30000 });
      await p.evaluate(() => cortexa.game().set({ mode: "explore", open: true, selection: null, testId: null })); // each part begins from the same page
      await p.evaluate(() => { cortexa.engine.settings.autoQuality = false; cortexa.engine.setQuality("low"); });
      if (await later.isVisible().catch(() => false)) await later.click();
      await play({ p, state: () => p.evaluate(() => cortexa.engine.probe.status), say: (t) => console.log(`  ${name}: ${t}`) });
      assert.deepEqual(faults, []);
      console.log(`ok      ${name}`);
    } catch (e) {
      failed++;
      console.log(`FAILED  ${name}: ${e.message.slice(0, 900)}${faults.length ? `\n  faults: ${faults.join("\n  ")}` : ""}`);
      if (shots) await p.screenshot({ path: `${shots}/failed-${name}.png` }).catch(() => {});
    }
    await context.close();
  }
  await browser.close();
  process.exit(failed ? 1 : 0);
})();
