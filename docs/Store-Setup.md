# Squiggle Sim shop: setup and launch

The shop is built and deployed at `www.squigglesim.xyz/shop`, but it is **locked**:

- Checkout refuses every order until `STORE_LIVE=true` is set in Vercel.
- Shop pages are marked noindex, kept out of the sitemap, and nothing on the site links to them.
- A red "Preview" banner shows on every shop page.

How an order flows once it's open: customer pays on Stripe's checkout page, then Stripe tells `/api/stripe-webhook`, then the webhook sends the order to Printful, then Printful prints and ships it. You hold no stock.

## 1. Printful (about 10 minutes)
1. Sign up at printful.com.
2. Go to **Stores**, add a store, and choose **Manual order platform / API**.
3. Add a billing card. Printful charges it for each order, and you keep the difference between your price and theirs.
4. Go to **Settings > API access** and create a token for that store.
5. Paste the token into `WhatIfStudio\secrets\printful_token.txt`.
6. On the PC, run `.venv\Scripts\python.exe tools\store_setup.py`. This is a check only: it shows each product, Printful's cost and your price.
7. Then run `tools\store_setup.py --create` to create the products in Printful.
8. Then run `tools\store_setup.py --mockups` to put Printful's real product photos on the shop pages. It needs the GitHub token.
9. **Order one sample of each product** from the Printful dashboard and check print quality before launching.

## 2. Stripe (about 10 minutes)
1. Sign up at stripe.com, connect your bank and finish the business details.
2. Go to **Developers > API keys** and copy the **Secret key**.
3. Go to **Developers > Webhooks**, add an endpoint with URL `https://www.squigglesim.xyz/api/stripe-webhook` and event `checkout.session.completed`, then copy its **Signing secret**.
4. Optional: turn on **Stripe Tax** if you need to collect sales tax. Check what applies to you.

## 3. Vercel environment variables
Go to **Project > Settings > Environment Variables** and add these. Redeploy after changing them.

| name | value |
|---|---|
| `STRIPE_SECRET_KEY` | Stripe secret key (`sk_live_...`, or `sk_test_...` to test) |
| `STRIPE_WEBHOOK_SECRET` | the webhook signing secret (`whsec_...`) |
| `PRINTFUL_TOKEN` | the Printful token |
| `PRINTFUL_AUTO_CONFIRM` | leave unset at first, so orders wait as drafts in Printful for you to approve. Set `true` to print automatically |
| `STRIPE_TAX` | `true` only if Stripe Tax is on |
| `STORE_LIVE` | `true` **only when you're ready to take orders** |

## 4. Test, then launch
1. **Test mode:** with test keys and `STORE_LIVE=true`, buy something using card `4242 4242 4242 4242`. Check that a draft order shows up in Printful, then delete the draft.
2. **Live keys:** switch to the live Stripe keys.
3. **Open the shop:** in `website/data/store.json`, set `"live": true` and rebuild (or ask Claude). That removes the preview banner, lets Google index the shop and adds it to the sitemap.
4. **Link from the home page:** point the home page shop cards at `/shop` (ask Claude).

To close the shop again, remove `STORE_LIVE` or set it to anything other than `true`, then redeploy.
