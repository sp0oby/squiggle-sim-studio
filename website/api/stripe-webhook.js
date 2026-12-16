// POST /api/stripe-webhook   (Stripe calls this after a successful payment)
// Verifies Stripe's signature, then creates the Printful order for the paid items.
// Each product variant in Printful has its external ID set to our SKU (tools/store_setup.py does this),
// so the order just lists our SKUs. PRINTFUL_AUTO_CONFIRM=true sends orders straight to printing;
// otherwise they wait as drafts in Printful for you to approve.
const crypto = require("crypto");

async function rawBody(req) {
  const chunks = [];
  for await (const c of req) chunks.push(typeof c === "string" ? Buffer.from(c) : c);
  return Buffer.concat(chunks);
}

function verify(raw, header, secret) {
  if (!header || !secret) return false;
  const parts = Object.fromEntries(header.split(",").map(p => { const i = p.indexOf("="); return [p.slice(0, i), p.slice(i + 1)]; }));
  const sigs = header.split(",").filter(p => p.startsWith("v1=")).map(p => p.slice(3));
  const t = Number(parts.t);
  if (!t || !sigs.length || Math.abs(Date.now() / 1000 - t) > 300) return false;
  const expected = crypto.createHmac("sha256", secret).update(`${t}.`).update(raw).digest("hex");
  return sigs.some(s => s.length === expected.length && crypto.timingSafeEqual(Buffer.from(s), Buffer.from(expected)));
}

module.exports = async (req, res) => {
  if (req.method !== "POST") return res.status(405).end();
  const raw = await rawBody(req);
  if (!verify(raw, req.headers["stripe-signature"], process.env.STRIPE_WEBHOOK_SECRET)) return res.status(400).send("bad signature");

  let event;
  try { event = JSON.parse(raw.toString("utf8")); } catch { return res.status(400).send("bad json"); }
  if (event.type !== "checkout.session.completed") return res.status(200).json({ ignored: event.type });

  const s = event.data.object;
  if (s.payment_status !== "paid") return res.status(200).json({ ignored: "unpaid" });
  const ship = (s.collected_information && s.collected_information.shipping_details) || s.shipping_details || {};
  const a = ship.address || {};
  let items = [];
  try { items = JSON.parse((s.metadata && s.metadata.items) || "[]"); } catch {}
  if (!items.length || !a.line1) { console.error("order missing items or address", s.id); return res.status(200).json({ skipped: true }); }

  const order = {
    external_id: s.id.slice(-32),
    shipping: "STANDARD",
    recipient: {
      name: ship.name || (s.customer_details && s.customer_details.name) || "",
      address1: a.line1, address2: a.line2 || "", city: a.city, state_code: a.state || "",
      country_code: a.country, zip: a.postal_code || "",
      email: s.customer_details && s.customer_details.email || ""
    },
    items: items.map(([sku, qty]) => ({ external_variant_id: sku, quantity: qty }))
  };
  const confirm = process.env.PRINTFUL_AUTO_CONFIRM === "true" ? "?confirm=true" : "";
  const headers = { Authorization: `Bearer ${process.env.PRINTFUL_TOKEN}`, "Content-Type": "application/json" };
  if (process.env.PRINTFUL_STORE_ID) headers["X-PF-Store-Id"] = process.env.PRINTFUL_STORE_ID;

  try {
    const r = await fetch(`https://api.printful.com/orders${confirm}`, { method: "POST", headers, body: JSON.stringify(order) });
    const j = await r.json().catch(() => ({}));
    if (r.ok) return res.status(200).json({ printful_order: j.result && j.result.id });
    const msg = JSON.stringify(j.error || j).slice(0, 400);
    if (/external[_ ]id/i.test(msg) && /exist|already|duplicate/i.test(msg)) return res.status(200).json({ duplicate: true });
    console.error("printful order failed", r.status, msg);
    return res.status(500).send("printful error");   // Stripe retries for up to 3 days
  } catch (e) {
    console.error("printful unreachable", e);
    return res.status(500).send("printful unreachable");
  }
};
