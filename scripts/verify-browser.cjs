const assert = require("node:assert/strict");
const { randomUUID } = require("node:crypto");
const { mkdir, writeFile } = require("node:fs/promises");
const { join } = require("node:path");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const frontend = (process.env.VERIFY_FRONTEND_URL || "http://localhost:5173").replace(/\/$/, "");
const api = (process.env.VERIFY_API_URL || "http://localhost:5015/api").replace(/\/$/, "");
const unique = randomUUID().slice(0, 8);
const password = randomUUID();
const storageKey = "smartparking.session.v1";
const errors = [];
const screenshots = process.env.VERIFY_SCREENSHOTS_DIR;
const demoAccounts = process.env.VERIFY_DEMO_ACCOUNT_FILE;
const sourceLabel = process.env.VERIFY_SOURCE_LABEL || "Recorded demo video";

async function capture(page, name) {
  if (screenshots) await page.screenshot({ path: join(screenshots, `${name}.png`), animations: "disabled" });
}

function nav(page, name) {
  return page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name, exact: true });
}

function apiRequest(request, method, endpoint) {
  return request.method() === method && request.url().toLowerCase() === (api + endpoint).toLowerCase();
}

function trackRequests(page, calls) {
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("request", (request) => {
    const url = request.url().toLowerCase();
    if (!url.startsWith(api.toLowerCase() + "/")) return;
    calls.push({
      path: url.slice(api.length),
      method: request.method(),
      bearer: Boolean(request.headers().authorization),
    });
  });
}

async function signup(page, role) {
  const email = `s5-${role}-${unique}@example.invalid`;
  await page.goto(frontend + "/register");
  await page.getByLabel("Full name").fill(`Browser Test ${role}`);
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  if (role === "provider") {
    await page.getByRole("combobox", { name: "Account type" }).click();
    await page.getByRole("option", { name: "Parking Provider" }).click();
  }
  await page.getByRole("button", { name: "Register" }).click();
  await page.waitForURL(frontend + "/login");
  return email;
}

async function login(page, email, role) {
  await page.getByRole("heading", { name: "Welcome back" }).waitFor();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  const result = page.waitForResponse((response) => apiRequest(response.request(), "POST", "/Auth/login"));
  await page.getByRole("button", { name: "Login" }).click();
  const response = await result;
  assert.ok(response.ok(), `Login returned ${response.status()}`);
  await page.waitForURL(frontend + "/" + role, { waitUntil: "commit" });
  const heading = role === "provider" ? "Provider Dashboard" : "Driver Dashboard";
  await page.getByRole("heading", { name: heading }).waitFor();
}

async function provisionLot(provider) {
  const name = `Browser Lot ${unique}`;
  await provider.getByLabel("Parking name").fill(name);
  await provider.getByLabel("Address").fill("University demo");
  await provider.getByLabel("Total spaces").fill("3");

  const creation = provider.waitForResponse((response) => apiRequest(response.request(), "POST", "/ParkingLots"));
  await provider.getByRole("button", { name: "Add Parking Lot" }).click();
  const response = await creation;
  assert.ok(response.ok(), `Provider lot creation returned ${response.status()}`);
  assert.equal((await response.json()).createdSlots, 3);
  assert.equal(Object.hasOwn(response.request().postDataJSON(), "providerId"), false);

  await provider.getByRole("article", { name }).waitFor();
  await provider.getByRole("button", { name: `Edit ${name}` }).click();
  const editing = provider.getByRole("dialog", { name: "Edit Parking Lot" });
  const updatedName = name + " updated";
  await editing.getByLabel("Parking name").fill(updatedName);
  await editing.getByRole("button", { name: "Save Changes" }).click();
  const updated = provider.getByRole("article", { name: updatedName });
  await updated.getByRole("button", { name: "Manage spaces" }).click();
  const spaces = provider.getByRole("dialog", { name: /Manage spaces/ });
  await spaces.getByRole("button", { name: "Edit A1", exact: true }).click();
  await spaces.getByLabel("Space name").fill("North-1");
  await spaces.getByRole("button", { name: "Save space" }).click();
  await spaces.getByText("Saved space North-1.", { exact: true }).waitFor();
  await spaces.getByLabel("Space name").fill("North-2");
  await spaces.getByRole("button", { name: "Save space" }).click();
  await spaces.getByText("Saved space North-2.", { exact: true }).waitFor();
  await spaces.getByRole("button", { name: "Close", exact: true }).click();
  return updatedName;
}

async function verifyProviderDeletion(provider) {
  const name = `Disposable Browser Lot ${unique}`;
  await provider.getByLabel("Parking name").fill(name);
  await provider.getByLabel("Address").fill("University demo");
  await provider.getByLabel("Total spaces").fill("1");
  await provider.getByRole("button", { name: "Add Parking Lot" }).click();
  const article = provider.getByRole("article", { name });
  await article.waitFor();
  provider.once("dialog", (dialog) => dialog.accept());
  await article.getByRole("button", { name: `Delete ${name}` }).click();
  await provider.getByText("Parking lot deleted successfully.").waitFor();
  await article.waitFor({ state: "detached" });
}

async function bookSlot(driver, lotName) {
  await driver.getByLabel("Plate number").fill(`DEMO${unique.toUpperCase()}`);
  await driver.getByLabel("Model").fill("Demo Vehicle");
  await driver.getByLabel("Color").fill("Blue");
  const vehicle = driver.waitForResponse((response) => apiRequest(response.request(), "POST", "/Vehicles"));
  await driver.getByRole("button", { name: "Add Vehicle" }).click();
  const vehicleResponse = await vehicle;
  assert.ok(vehicleResponse.ok(), `Vehicle creation returned ${vehicleResponse.status()}`);
  assert.equal(Object.hasOwn(vehicleResponse.request().postDataJSON(), "userId"), false);

  const lot = driver.getByRole("article", { name: lotName });
  await lot.scrollIntoViewIfNeeded();
  await lot.getByRole("button", { name: "Reserve" }).click();
  const dialog = driver.getByRole("dialog", { name: `Reserve ${lotName}` });

  const start = new Date(Math.ceil(Date.now() / 60_000) * 60_000 + 86_400_000);
  const end = new Date(start.getTime() + 3_600_000);
  const localInput = (date) => driver.evaluate((timestamp) => {
    const time = new Date(timestamp);
    return new Date(timestamp - time.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
  }, date.getTime());

  await dialog.getByLabel("Start time").fill(await localInput(start));
  await dialog.getByLabel("End time").fill(await localInput(end));
  await dialog.getByRole("combobox", { name: "Parking space" }).click();
  await driver.getByRole("option", { name: /^North-1/ }).click();
  const booking = driver.waitForResponse((response) => apiRequest(response.request(), "POST", "/Reservations"));
  await dialog.getByRole("button", { name: "Confirm Reservation" }).click();

  const bookingResponse = await booking;
  assert.ok(bookingResponse.ok(), `Reservation returned ${bookingResponse.status()}`);
  const { slotId, slotNumber } = await bookingResponse.json();
  const body = bookingResponse.request().postDataJSON();
  assert.equal(body.startTime, start.toISOString());
  assert.equal(body.endTime, end.toISOString());
  assert.equal(body.slotId, slotId);
  assert.equal(slotNumber, "North-1");
  await driver.getByText(/Reservation created successfully/).waitFor();
  await driver.getByRole("list", { name: "Space and reservation status" })
    .getByText(new RegExp(`^Space ${slotId} · .* · Your reservation$`)).waitFor();
  const confirmed = driver.getByText("confirmed", { exact: true });
  await confirmed.waitFor();
  await driver.locator('svg text').getByText("North-1", { exact: true }).waitFor();
  await confirmed.scrollIntoViewIfNeeded();
  await capture(driver, "driver-reservation");
}

async function checkPublicMonitoring(page, initialRequestAt) {
  const view = page.getByRole("region", { name: "Live parking availability" });
  await page.getByRole("heading", { name: "Smart Parking Live Monitoring" }).waitFor();
  await view.getByRole("img", { name: "Schematic of monitored parking spaces" }).waitFor();
  assert.equal(await view.locator("polygon").count(), 3);
  assert.equal(await view.locator("img, svg image, video, canvas").count(), 0);
  assert.equal(await view.getByRole("form", { name: "Reservations for selected time" }).count(), 0);
  assert.equal(await view.getByText("Your reservation", { exact: true }).count(), 0);
  const counts = await view.locator('[aria-label="Physical occupancy counts"] dd').allTextContents();
  const [total, free, occupied, unknown] = counts.map(Number);
  assert.equal(total, 3);
  assert.equal(free + occupied + unknown, total);
  for (const label of ["Camera connection", "Processing", "Last publication", "Refreshes every 15 seconds", sourceLabel]) {
    await view.getByText(label, { exact: true }).waitFor();
  }
  if (process.env.VERIFY_FRAME_ID) {
    await view.locator("[data-frame-id]").waitFor();
    assert.match(await view.locator("[data-frame-id]").getAttribute("data-frame-id"), /^[0-9a-f]{32}$/);
  }
  await view.getByText(/Face and plate redaction can miss/).waitFor();
  await view.getByText(/Reserved describes a booking/).waitFor();
  const request = page.waitForRequest((item) => apiRequest(item, "GET", "/occupancy"), { timeout: 25_000 });
  const previous = await view.locator("time").first().getAttribute("datetime");
  assert.equal(Boolean((await request).headers().authorization), false);
  const elapsed = (performance.now() - initialRequestAt) / 1000;
  assert.ok(elapsed >= 13.5 && elapsed <= 17.5, `Unexpected browser refresh interval ${elapsed.toFixed(2)} s`);
  console.log(`Public monitoring repeated its anonymous occupancy request after ${elapsed.toFixed(2)} s`);
  await page.waitForFunction((timestamp) => {
    const published = document.querySelector('[aria-label="Live parking availability"] time');
    return published?.dateTime && published.dateTime !== timestamp;
  }, previous, { timeout: 30_000 });

  if (screenshots) {
    await view.getByText("Processing normally", { exact: true }).waitFor({ timeout: 90_000 });
    await view.locator('g[aria-label$=", Occupied"]').first().waitFor({ timeout: 90_000 });
    await capture(page, "live-monitoring");
    await view.getByText("Invalid frame", { exact: true }).waitFor({ timeout: 100_000 });
    await view.getByText("Invalid frame rejected before analysis", { exact: true }).waitFor();
    assert.equal(await view.locator('g[aria-label$=", Unknown"]').count(), 3);
    await capture(page, "live-monitoring-unknown");
  }

  await page.setViewportSize({ width: 390, height: 844 });
  assert.equal(await view.locator("polygon").count(), 3);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));

  const occupancyUrl = (url) => url.href.toLowerCase() === (api + "/occupancy").toLowerCase();
  await page.route(occupancyUrl, (route) => route.fulfill({ status: 503 }));
  await page.reload();
  await view.getByText("The occupancy feed is unavailable.").waitFor();
  assert.equal(await view.locator("polygon").count(), 0);
  assert.deepEqual(await view.locator('[aria-label="Physical occupancy counts"] dd').allTextContents(), ["—", "—", "—", "—"]);
  await page.unroute(occupancyUrl);
  await view.getByRole("img", { name: "Schematic of monitored parking spaces" }).waitFor({ timeout: 25_000 });
}

async function checkLiveMap(driver) {
  const feed = await fetch(api + "/occupancy");
  assert.ok(feed.ok, `Public occupancy returned ${feed.status}`);
  const rows = await feed.json();
  assert.ok(Array.isArray(rows) && rows.length === 3, "Expected three calibrated demo slots");

  const view = driver.getByRole("region", { name: "Live parking availability" });
  await view.getByRole("img", { name: "Schematic of monitored parking spaces" }).waitFor();
  assert.equal(await view.locator("polygon").count(), 3);
  assert.equal(await view.locator("svg image, video, canvas").count(), 0);
  for (const state of ["Free", "Occupied", "Unknown"]) {
    await view.getByText(new RegExp(`^${state} \\d+$`)).waitFor();
  }
  await view.getByText("Camera-observed occupancy and reservations are tracked separately.").waitFor();
  const publishedAt = view.locator("time").first();
  const timestamp = await publishedAt.getAttribute("datetime");
  await driver.waitForFunction((previous) => {
    const published = document.querySelector('[aria-labelledby="live-occupancy-title"] time');
    return published?.dateTime && published.dateTime !== previous;
  }, timestamp, { timeout: 40_000 });
  await driver.setViewportSize({ width: 390, height: 844 });
  assert.equal(await view.locator("polygon").count(), 3);
  assert.ok(await view.evaluate((element) => element.getBoundingClientRect().width < 390));
}

async function checkReservationCombinations(driver) {
  const rows = await (await fetch(api + "/occupancy")).json();
  const physical = ["Free", "Occupied", "Unknown"];
  const reservation = ["Unreserved", "Reserved", "Your reservation"];
  const fills = new Map();
  const bookingsUrl = (url) => url.href.toLowerCase().startsWith((api + "/Reservations/map/").toLowerCase());
  const occupancyUrl = (url) => url.href.toLowerCase() === (api + "/occupancy").toLowerCase();
  let rotation = 0;
  await driver.route(occupancyUrl, (route) => route.fulfill({ json: rows.map((row, index) => ({
    ...row, occupancy: physical[index].toLowerCase(),
  })) }));
  await driver.route(bookingsUrl, (route) => route.fulfill({ json: rows.flatMap(({ slotId }, index) => {
    const kind = (index + rotation) % 3;
    return kind ? [{ slotId, reservedByYou: kind === 2 }] : [];
  }) }));

  await driver.reload();
  const statuses = driver.getByRole("list", { name: "Space and reservation status" });
  for (let phase = 0; phase < 3; phase++) {
    rotation = phase;
    if (phase) {
      await driver.getByLabel("Window start").fill(`2030-06-0${phase}T10:00`);
      await driver.getByLabel("Window end").fill(`2030-06-0${phase}T12:00`);
      await driver.getByRole("button", { name: "Show reservations" }).click();
    }
    for (const [index, { slotId }] of rows.entries()) {
      const booking = reservation[(index + phase) % 3];
      await statuses.getByText(`Space ${slotId} · ${physical[index]} · ${booking}`, { exact: true }).waitFor();
      const polygon = driver.locator(`g[aria-label^="Space ${slotId}, ${physical[index]}"] polygon`);
      const fill = await polygon.getAttribute("fill");
      if (phase === 0) fills.set(slotId, fill);
      assert.equal(fill, fills.get(slotId));
      assert.equal(Boolean(await polygon.getAttribute("stroke-dasharray")), booking === "Reserved");
      assert.equal(await polygon.getAttribute("stroke-width"), booking === "Unreserved" ? "2" : "4");
    }
  }
  await driver.unroute(bookingsUrl);
  await driver.unroute(occupancyUrl);
  console.log("PASS nine physical-occupancy and reservation combinations with deterministic browser fixtures");
}

async function verify() {
  const options = process.env.CHROMIUM_EXECUTABLE ? { executablePath: process.env.CHROMIUM_EXECUTABLE } : {};
  const browser = await chromium.launch(options);

  try {
    if (screenshots) await mkdir(screenshots, { recursive: true });
    const viewport = { width: 1360, height: 900 };
    const provider = await browser.newPage({ viewport });
    const providerCalls = [];
    trackRequests(provider, providerCalls);
    const providerEmail = await signup(provider, "provider");
    await login(provider, providerEmail, "provider");
    const lotName = await provisionLot(provider);

    await provider.reload();
    await provider.getByRole("article", { name: lotName }).waitFor();
    await capture(provider, "provider-dashboard");
    await verifyProviderDeletion(provider);
    await nav(provider, "Live Monitoring").click();
    await provider.getByRole("heading", { name: "Smart Parking Live Monitoring" }).waitFor();
    await nav(provider, "Dashboard").click();
    await provider.getByRole("heading", { name: "Provider Dashboard" }).waitFor();
    await provider.getByRole("button", { name: "Logout" }).click();
    await provider.waitForURL(frontend + "/login");
    await provider.goto(frontend + "/provider");
    await provider.waitForURL(frontend + "/login");

    const driver = await browser.newPage({ timezoneId: "America/New_York", viewport });
    const driverCalls = [];
    trackRequests(driver, driverCalls);
    const driverEmail = await signup(driver, "driver");
    await login(driver, driverEmail, "driver");
    if (demoAccounts) {
      await writeFile(demoAccounts, JSON.stringify({ providerEmail, driverEmail, password }) + "\n", { mode: 0o600, flag: "wx" });
    }

    await driver.goto(frontend + "/provider");
    await driver.waitForURL(frontend + "/driver", { waitUntil: "commit" });
    await nav(driver, "Live Monitoring").click();
    await driver.getByRole("heading", { name: "Smart Parking Live Monitoring" }).waitFor();
    await nav(driver, "Dashboard").click();
    await driver.getByRole("heading", { name: "Driver Dashboard" }).waitFor();
    await bookSlot(driver, lotName);
    await driver.evaluate(() => window.scrollTo(0, 0));
    await capture(driver, "driver-dashboard");
    await checkLiveMap(driver);
    await checkReservationCombinations(driver);

    assert.ok(providerCalls.some((call) => call.path === "/parkinglots" && call.method === "POST" && call.bearer));
    assert.ok(driverCalls.some((call) => call.path === "/vehicles" && call.method === "POST" && call.bearer));
    assert.ok(driverCalls.some((call) => call.path === "/occupancy" && !call.bearer));
    assert.equal([...providerCalls, ...driverCalls].some(
      (call) => (call.path.startsWith("/auth/") || call.path === "/occupancy") && call.bearer,
    ), false);

    const protectedRequest = (url) => url.href.toLowerCase() === (api + "/ParkingLots").toLowerCase();
    await driver.route(protectedRequest, (route) => {
      if (route.request().method() !== "GET") return route.continue();
      return route.fulfill({
        status: 401,
        headers: { "Access-Control-Allow-Origin": frontend },
      });
    });
    await driver.reload();
    await driver.waitForURL(frontend + "/login");
    assert.equal(await driver.evaluate((key) => !sessionStorage.getItem(key), storageKey), true);
    await driver.unroute(protectedRequest);

    await login(driver, driverEmail, "driver");
    await driver.evaluate((key) => {
      const session = JSON.parse(sessionStorage.getItem(key));
      session.expiresAt = new Date(Date.now() + 4_000).toISOString();
      sessionStorage.setItem(key, JSON.stringify(session));
    }, storageKey);
    await driver.reload();
    await driver.waitForURL(frontend + "/login", { timeout: 15_000 });
    assert.equal(await driver.evaluate((key) => !sessionStorage.getItem(key), storageKey), true);

    const guest = await browser.newPage({ viewport });
    const guestCalls = [];
    trackRequests(guest, guestCalls);
    await guest.goto(frontend);
    await guest.waitForURL(frontend + "/monitoring");
    await guest.getByRole("link", { name: "Sign in", exact: true }).click();
    await guest.waitForURL(frontend + "/login");
    const firstPoll = guest.waitForRequest((item) => apiRequest(item, "GET", "/occupancy")).then(() => performance.now());
    await guest.getByRole("link", { name: "Live Monitoring" }).click();
    await guest.waitForURL(frontend + "/monitoring");
    await checkPublicMonitoring(guest, await firstPoll);
    assert.equal(guestCalls.some((call) => call.path.startsWith("/reservations/")), false);

    assert.deepEqual(errors, []);
    console.log("PASS Chromium signup/login, Provider create/edit/delete, Driver vehicle/booking, public monitoring, polling and feed recovery, role navigation, mobile layout, reload, logout, 401 and expiry");
  } finally {
    await browser.close();
  }
}

verify().catch((error) => {
  console.error(String(error.stack || error.message).replaceAll(password, "[test password]"));
  process.exitCode = 1;
});
