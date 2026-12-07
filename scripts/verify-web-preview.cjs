// Run against an isolated, fresh demo database and the three-space Garage calibration.
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { createHash, randomUUID } = require("node:crypto");
const { mkdir, readFile, writeFile } = require("node:fs/promises");
const { join } = require("node:path");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const web = "http://localhost:5173";
const api = process.env.VERIFY_API_URL || "http://localhost:5015/api";
const preview = process.env.VERIFY_PREVIEW_ORIGIN || "http://localhost:5017";
const edge = process.env.VERIFY_EDGE_PREVIEW_ORIGIN || "http://127.0.0.1:8877";
const screenshots = process.env.VERIFY_SCREENSHOTS_DIR;
const project = process.env.VERIFY_PREVIEW_FAULTS_PROJECT;
const imageSelector = "img[data-preview-frame]";
const headers = { Origin: web, "X-Parking-Preview": "1" };

async function capture(page, filename) {
  if (screenshots) await page.screenshot({ path: join(screenshots, filename), animations: "disabled" });
}

async function get(path, options = {}) {
  return fetch(api + path, { ...options, signal: AbortSignal.timeout(6500) });
}

async function send(path, body, token, method = "POST") {
  const response = await get(path, {
    method, body: JSON.stringify(body), headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });
  assert.ok(response.ok, `${method} ${path} returned ${response.status}`);
  return response.json();
}

async function createAccount(role, fullName, password) {
  const email = `${randomUUID()}@example.invalid`;
  await send("/auth/register", { fullName, email, password, role });
  return { email, password };
}

async function find(check, timeout = 30_000) {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    const result = await check();
    if (result) return result;
    await new Promise((resolve) => setTimeout(resolve, 500));
  }
  throw new Error(`Timed out after ${timeout} ms waiting for preview verification`);
}

async function current() {
  const response = await get("/occupancy");
  return response.ok ? response.json() : [];
}

function framePath(row, frame = row.frameId) {
  return `/api/local-preview/${row.lotId}/${frame}`;
}

function getPreview(row, { token, origin = preview, requestHeaders = headers, frame } = {}) {
  return fetch(origin + framePath(row, frame), {
    headers: { ...requestHeaders, ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    signal: AbortSignal.timeout(7000),
  });
}

async function login(browser, { email, password }, role, viewport = { width: 1440, height: 1080 }) {
  const page = await browser.newPage({ viewport });
  await page.goto(web + "/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Login" }).click();
  await page.waitForURL(`**/${role}`);
  await page.goto(web + "/monitoring");
  return page;
}

function docker(...args) {
  return execFileSync("docker", args, { encoding: "utf8", timeout: 30_000 }).trim();
}

function cronSignal(signal) {
  docker("exec", `${project}-edge-1`, "python", "-c",
    "import os, pathlib, signal, sys\nfor path in pathlib.Path('/proc').glob('[0-9]*/comm'):\n" +
    " try:\n  if path.read_text().strip() == 'supercronic':\n" +
    "   os.kill(int(path.parent.name), getattr(signal, sys.argv[1]))\n   sys.exit(0)\n except FileNotFoundError:\n  pass\nsys.exit(1)", signal);
}

async function runFaults(page, token, initial) {
  const image = page.locator(imageSelector);
  docker("exec", `${project}-edge-1`, "supercronic", "-test", "/app/parking_edge/publish.crontab");
  try {
    docker("stop", `${project}-replay-publisher-1`);
    await image.waitFor({ state: "detached", timeout: 15_000 });
    await page.getByText("Reconnecting", { exact: true }).waitFor({ timeout: 30_000 });
    assert.equal((await current()).every((row) => row.occupancy === "unknown"), true);
    assert.equal((await getPreview(initial, { token })).status, 503);
    await capture(page, "rtsp-interrupted.png");
  } finally {
    docker("start", `${project}-replay-publisher-1`);
  }
  await image.waitFor({ timeout: 45_000 });
  console.log("PASS actual RTSP interruption and fresh image after recovery");

  try {
    cronSignal("SIGSTOP");
    const rows = await current();
    assert.ok(rows[0]?.frameId);
    await find(async () => (await getPreview(rows[0], { token })).status === 503, 38_000);
    await image.waitFor({ state: "detached" });
    await find(async () => (await current()).some((row) => row.processingStatus === "stale"), 16_000);
  } finally {
    cronSignal("SIGCONT");
  }
  await image.waitFor({ timeout: 45_000 });
  console.log("PASS expired publication rejected while RTSP continues, and cron recovery");
}

async function createFixture() {
  const password = randomUUID();
  const owner = await createAccount("provider", "Demo Provider", password);
  const other = await createAccount("provider", "Other Demo Provider", password);
  const driver = await createAccount("driver", "Demo Driver", password);
  const token = (await send("/auth/login", owner)).accessToken;
  const lot = await send("/parkinglots", { lotName: "Garage demonstration", address: "Intel Garage replay", totalSpaces: 3 }, token);
  assert.equal(lot.parkingLot.lotId, 1, "Start this test with a fresh database and the stock Garage calibration.");
  for (const slotId of [1, 2, 3]) {
    await send(`/parkinglots/1/slots/${slotId}`, {
      slotNumber: `Garage-${slotId}`, slotType: "standard", floorLevel: 0, bookable: true,
    }, token, "PUT");
  }
  return { owner, other, driver };
}

async function loadFixture() {
  const path = process.env.VERIFY_PREVIEW_FIXTURE_FILE;
  if (!path) return createFixture();
  try {
    return JSON.parse(await readFile(path, "utf8"));
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
    const fixture = await createFixture();
    await writeFile(path, JSON.stringify(fixture), { mode: 0o600, flag: "wx" });
    return fixture;
  }
}

async function main() {
  if (screenshots) await mkdir(screenshots, { recursive: true });
  const { owner, other, driver } = await loadFixture();
  const token = (await send("/auth/login", owner)).accessToken;
  const otherToken = (await send("/auth/login", other)).accessToken;
  const driverToken = (await send("/auth/login", driver)).accessToken;
  const ready = await find(async () => (await current()).find((row) => row.processingStatus === "ok"));
  const direct = await fetch(edge + "/snapshot");
  assert.equal(direct.status, 404);
  const blocked = [
    [{}, 401],
    [{ token: driverToken }, 403],
    [{ token: otherToken }, 404],
    [{ token, origin: new URL(api).origin }, 404],
    [{ token, origin: preview.replace("localhost", "127.0.0.1") }, 404],
    [{ token, requestHeaders: {} }, 404],
    [{ token, requestHeaders: { ...headers, Origin: "https://example.invalid" } }, 404],
    [{ token, requestHeaders: { ...headers, Forwarded: "for=127.0.0.1" } }, 404],
  ];
  for (const [options, expected] of blocked) {
    const response = await getPreview(ready, options);
    assert.equal(response.status, expected);
    assert.ok(response.headers.get("cache-control")?.includes("no-store"));
    assert.doesNotMatch(await response.text(), /iVBORw0KGgo/);
  }
  assert.equal((await fetch(preview + "/api/occupancy")).status, 404);
  const alternateFrame = randomUUID().replaceAll("-", "");
  await find(async () => (await getPreview(ready, { token, frame: alternateFrame })).status === 409);
  console.log("PASS local listener, exact origin, auth role, ownership, edge key and expected frame required");

  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_EXECUTABLE });
  try {
    const guest = await browser.newPage({ viewport: { width: 1440, height: 1080 } });
    const guestRequests = [];
    guest.on("request", (request) => {
      if (request.url().includes("/api/local-preview")) guestRequests.push(request.url());
    });
    await guest.goto(web + "/monitoring");
    await guest.getByRole("img", { name: "Schematic of monitored parking spaces" }).waitFor();
    assert.equal(await guest.locator("main img, main video, main canvas").count(), 0);
    assert.equal(await guest.getByRole("region", { name: "Camera feed" }).count(), 0);
    assert.deepEqual(guestRequests, []);
    await capture(guest, "public-geometry.png");
    await guest.close();

    const visitor = await login(browser, other, "provider");
    await visitor.getByText("Camera preview unavailable").waitFor();
    await visitor.waitForResponse((response) => response.url().startsWith(preview) && response.status() === 404);
    assert.equal(await visitor.locator(imageSelector).count(), 0);
    await visitor.close();

    const driverPage = await login(browser, driver, "driver");
    await driverPage.getByRole("img", { name: "Schematic of monitored parking spaces" }).waitFor();
    assert.equal(await driverPage.getByRole("region", { name: "Camera feed" }).count(), 0);
    await driverPage.close();

    const page = await login(browser, owner, "provider");
    const image = page.locator(imageSelector);
    const packet = await find(async () => {
      const rows = await current();
      const first = rows[0];
      if (!first?.frameId || !rows.some((row) => row.occupancy === "occupied")) return null;
      const response = await getPreview(first, { token });
      if (!response.ok) return null;
      const data = await response.json();
      if (!data.faceMasks && !data.plateMasks) return null;
      if ((await image.getAttribute("data-preview-frame", { timeout: 5000 }).catch(() => null)) !== data.frameId) return null;
      const pixels = await image.evaluate(async (img) => {
        const { src } = img;
        await img.decode();
        const bytes = await (await fetch(src)).arrayBuffer();
        const hash = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)))
          .map((part) => part.toString(16).padStart(2, "0")).join("");
        return [hash, img.naturalWidth, img.naturalHeight, img.dataset.previewFrame];
      }).catch(() => null);
      if (!pixels || pixels[3] !== data.frameId) return null;
      assert.equal(pixels[0], createHash("sha256").update(Buffer.from(data.png, "base64")).digest("hex"));
      assert.ok(pixels[1] > 600 && pixels[1] <= 900 && pixels[2] > 350 && pixels[2] <= 640);
      const [mapId, labels] = await page.evaluate(() => [
        document.querySelector("[data-frame-id]")?.dataset.frameId,
        [...document.querySelectorAll('[aria-label="Camera space names and states"] > li')].map((element) => element.textContent),
      ]);
      if (mapId !== data.frameId) return null;
      assert.equal(Date.parse(data.capturedAt), Date.parse(first.observedAt));
      assert.equal(Date.parse(data.publishedAt), Date.parse(first.publishedAt));
      assert.deepEqual(data.spaces.map(({ slotId, occupancy }) => ({ slotId, occupancy })),
        rows.map(({ slotId, occupancy }) => ({ slotId, occupancy })));
      for (const space of data.spaces)
        assert.ok(labels.some((label) => label === `${space.name} · ID ${space.slotId} · ${space.occupancy[0].toUpperCase()}${space.occupancy.slice(1)}`));
      await capture(page, "provider-camera-and-map.png");
      console.log("PASS actual PNG decoded in React, exact image hash, frame ID, timestamps, states and names", data.frameId,
        "masks", data.faceMasks, data.plateMasks);
      return first;
    }, 150_000);

    await page.getByRole("button", { name: "Fullscreen" }).click();
    const fullscreen = page.getByRole("dialog", { name: "Camera feed" });
    await fullscreen.locator(imageSelector).waitFor({ timeout: 20_000 });
    await capture(page, "provider-fullscreen.png");
    await fullscreen.getByRole("button", { name: "Close fullscreen" }).click();

    const mobile = await login(browser, owner, "provider", { width: 390, height: 844 });
    await mobile.locator(imageSelector).waitFor({ timeout: 20_000 });
    assert.ok(await mobile.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
    await mobile.close();
    console.log("PASS fullscreen, responsive layout, anonymous and Driver geometry-only, and non-owner blank preview");
    if (project) await runFaults(page, token, packet);
  } finally {
    await browser.close();
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
