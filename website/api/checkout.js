// POST /api/checkout  {items:[{sku, qty}]}  ->  {url} of a Stripe Checkout page.
// Prices come only from _catalog.js (built from data/store.json), never from the browser.
// Locked until the Vercel environment variable STORE_LIVE is "true".
const CAT = require("./_catalog.js");

const CLOSED = "The shop isn't open yet. Orders open soon: subscribe on YouTube to hear first.";

function form(obj, prefix = "", out = []) {
  for (const [k, v] of Object.entries(obj)) {
    if (v === undefined || v === null) continue;
    const key = prefix ? `${prefix}[${k}]` : k;
    if (typeof v === "object") form(v, key, out);
    else out.push(encodeURIComponent(key) + "=" + encodeURIComponent(String(v)));
  }
  return out.join("&");
}

async function readJson(req) {
  if (req.body && typeof req.body === "object") return req.body;
  const chunks = [];
  for await (const c of req) chunks.push(c);
  try { return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}"); } catch { return {}; }
}

module.exports = async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") return res.status(405).json({ message: "Use POST." });
  if (process.env.STORE_LIVE !== "true" || !process.env.STRIPE_SECRET_KEY) return res.status(503).json({ message: CLOSED });

  const body = await readJson(req);
  const raw = Array.isArray(body.items) ? body.items.slice(0, 20) : [];
  const merged = {};
  for (const it of raw) {
    const sku = String(it && it.sku || "");
    const qty = Math.floor(Number(it && it.qty));
    if (!CAT.items[sku] || !(qty >= 1)) continue;
    merged[sku] = Math.min(10, (merged[sku] || 0) + qty);
  }
  const skus = Object.keys(merged);
  if (!skus.length) return res.status(400).json({ message: "Your cart is empty." });

  const subtotal = skus.reduce((a, s) => a + CAT.items[s].price_cents * merged[s], 0);
  const sh = CAT.shipping;
  const shipCents = sh.free_over_cents && subtotal >= sh.free_over_cents ? 0 : sh.standard_cents;
  const site = (process.env.SITE_URL || CAT.site).replace(/\/$/, "");

  const params = {
    mode: "payment",
    success_url: `${site}/shop/thanks?order={CHECKOUT_SESSION_ID}`,
    cancel_url: `${site}/shop`,
    allow_promotion_codes: "true",
    billing_address_collection: "auto",
    phone_number_collection: { enabled: "false" },
    shipping_address_collection: { allowed_countries: Object.fromEntries(sh.countries.map((c, i) => [i, c])) },
    shipping_options: { 0: { shipping_rate_data: {
      type: "fixed_amount", display_name: shipCents ? sh.label : "Free shipping",
      fixed_amount: { amount: shipCents, currency: CAT.currency } } } },
    automatic_tax: { enabled: process.env.STRIPE_TAX === "true" ? "true" : "false" },
    // The webhook reads this to send the order to Printful.
    metadata: { items: JSON.stringify(skus.map(s => [s, merged[s]])) },
    line_items: Object.fromEntries(skus.map((s, i) => [i, {
      quantity: merged[s],
      price_data: { currency: CAT.currency, unit_amount: CAT.items[s].price_cents,
                    product_data: { name: CAT.items[s].name, metadata: { sku: s } } } }]))
  };

  try {
    const r = await fetch("https://api.stripe.com/v1/checkout/sessions", {
      method: "POST",
      headers: { Authorization: `Bearer ${process.env.STRIPE_SECRET_KEY}`, "Content-Type": "application/x-www-form-urlencoded" },
      body: form(params)
    });
    const j = await r.json();
    if (!r.ok || !j.url) {
      console.error("stripe checkout error", r.status, j.error && j.error.message);
      return res.status(502).json({ message: "Checkout didn't start. Please try again in a minute." });
    }
    return res.status(200).json({ url: j.url });
  } catch (e) {
    console.error("stripe unreachable", e);
    return res.status(502).json({ message: "Checkout didn't start. Please try again in a minute." });
  }
};
