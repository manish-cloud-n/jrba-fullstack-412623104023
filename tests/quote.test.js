process.env.TZ = "Asia/Kolkata";

const test = require("node:test");
const assert = require("node:assert");
const q = require("../static/quote.js");

test("slotLabel shows 12 PM for noon", () => {
  assert.strictEqual(q.slotLabel(12), "12 PM");
});

test("T1 quote URL uses correct parameter", () => {
  assert.strictEqual(
    q.buildQuoteUrl(1, "2026-12-12", 18, 2),
    "/api/quote?court_id=1&date=2026-12-12&start_hour=18&hours=2"
  );
});

test("T2 quote summary displays correct total", () => {
  const quote = {
    lines: [{ hour: 10, rate: 375 }],
    subtotal: 375,
    gst: 68,
    total: 443,
  };

  assert.strictEqual(q.quoteSummary(quote), "1 hour: ₹375 + GST ₹68 = ₹443");
});
test("T6 todayISO returns Indian date", () => {
  const now = new Date("2026-12-14T20:00:00Z");

  assert.strictEqual(q.todayISO(now), "2026-12-15");
});
