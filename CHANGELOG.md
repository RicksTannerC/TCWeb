# Change log

The running record of what changed in The T-Shirt Brand, why, and how it was
checked. Newest first. One entry per change (or tight group of changes), each
pointing at the commit(s) that carry it.

> **Format note.** The layout below is a working format. It will be brought in
> line with the FDR / SDR process once that guide is added to the repo; until
> then, entries record: **What** changed, **Why**, **Files**, **Verified** (how it
> was tested), and **Follow-ups** (anything left open).

---

## 2026-12-01 — Front and back mockups from Printful, and the artwork shown in its tiles (not deployed)

- **What:** (1) The listing editor has a **Mockups: front and back** section with a **Draw mockups** button. It asks
  Printful's mockup generator to draw every print area on the shirt in the listing's color, then checks on its own every
  15 seconds (up to 8 times) and shows the pictures, front first. It needs no product on Printful, so it works before a
  first send, and it is drawn from the placement, size and position set on the listing. (2) The pictures are kept on the
  listing with when they were drawn and a fingerprint of what they show, so a change to the shirt, color, a print or its
  artwork flags them **out of date**. (3) The **Artwork** tile and each **additional print area** tile now show the
  artwork file itself (on a light checkered ground, so a transparent or white design reads), through the existing
  private, staff-only artwork view.
- **Why:** the "How it looks on Printful" panel can only show what Printful stores with a product, which is one picture
  of the front. The owner wanted the back, on the shirt, and wanted to see the artwork where it is edited.
- **How:** new supplier-port calls `start_mockups` and `read_mockups` (neutral `MockupResult`), the Printful adapter and
  client speak its mockup generator (`create-task`, `task`), the in-memory supplier answers too, and
  `ProductDesk.start_mockups`/`check_mockups` match the blank afresh (so a changed color is not drawn in the old one) and
  keep the result. Unlike a store product, the generator honours each file's position, so every file is sent with its
  box: a positioned raster print is already a whole-area file, a plain one is fitted to the area, an SVG goes with its
  box. New `core.artwork.plan_box` gives that box. A job key is only ever plain characters before it goes into a request.
- **Data:** one new column, `Listing.printful_mockups` (migration `0020`, empty by default). Nothing else is rewritten.
- **Files:** `tshirtbrand/core/fulfilment/{model,ports,api}.py`, `core/catalogue/{model,ports,usecases}.py`,
  `core/artwork/{model,api}.py`, `adapters/suppliers/{printful/client,printful/supplier,memory/supplier}.py`,
  `adapters/persistence/django_orm/listings.py`, `shop/{models,supplier_bridge,listing_sync}.py`,
  `shop/migrations/0020_listing_printful_mockups.py`, `entrypoints/console/{listings,urls}.py`, templates
  `listing_edit.html`, `_mockup_panel.html`, `_artwork_thumb.html`, and `console.css`.
- **Verified:** new tests for the wire format (positions, front then back, only https images, hostile job keys, the key
  as a query parameter), the use cases, the boxes, the stored values and the out-of-date check, the panel's states
  (drawing, done, still drawing, gave up, failed, refused) and the editor tiles; full suite 882 tests OK. Checked in
  the browser against a scratch database with the canned supplier: the panel drew, checked again by itself and showed
  front and back; the artwork tiles showed both files. **Not checked against Printful itself**: nothing in this change
  has contacted it. The first real press of Draw mockups is the first real test (Printful limits how often mockups can
  be asked for, and its picture links are kept only for a while; both are reported on the page, not hidden).
- **Deploy note:** needs `migrate` (adds the column), `collectstatic` (the stylesheet changed) and a restart.
- **Follow-ups:** the mockups are not yet offered as shop images; they could feed the Imagery section later.

---

## 2026-11-27 — Sizes paste as length then width; messages name what is actually wrong (not deployed until a restart)

- **What:** (1) The template's Sizes box now reads `label, length, width` (it was width first), so a size table copied
  with length before width pastes as it is. Stored fields are unchanged (`height_in` is the length, `width_in` the
  width). (2) When sizes don't match Printful, the message says whether the color or the size names are wrong and names
  the sizes; it used to blame the color either way. A listing with no sizes says so. (3) Messages that still named the
  removed buttons (Match sizes, Re-send, Refresh sizes) now name the one Printful button.
- **Why:** the owner's Bella + Canvas template had been saved before tab-separated pastes parsed (fixed 2026-10-28),
  so its sizes were whole rows such as `S 28 18` and matched nothing. The 10-28 fix did not repair saved data.
- **Data (live database):** the owner corrected the template in the console. After a verified backup
  (`2026-11-27_192057`), the four sizes on the one draft listing made from it were corrected by script, with approval, to
  S/M/L/XL with their length and width. No orders referenced the listing.
- **Files:** `tshirtbrand/entrypoints/console/catalogue_setup.py` (`parse_sizes`, `format_sizes`), `listings.py`
  (`_match_sizes` and messages), `shop/supplier_bridge.py`, templates `template_edit.html`, `listing_edit.html`.
- **Verified:** full suite; new tests for the paste order, repairing an old row by saving again, and both messages.
  Nothing contacted Printful.
- **Deploy note:** restart the site; no migration and no `collectstatic`. Until then the Sizes box still reads width
  first.
- **Follow-ups:** if Printful makes a product but its size ids can't be read back, the only fix in the console is
  "Rebuild on Printful", which makes another product. A read-only "read the ids again" would avoid that.

---

## 2026-11-18 — Console redesign, phases 3 to 5: orders, money, content, setup, sign-in step, cleanup (nothing deployed)

- **What:** the rest of the console is in the glass look. Orders: the queue, and the order page with the approval first
  and address, items, fulfillments and the other actions below. Money (pricing table in one dense bubble, books as
  figures), Content (messages with an Open / All switch, pages), Setup (templates, collections, template and collection
  and page editors, the Printful catalog search results), and the second-factor sign-in page. The temporary legacy stylesheet
  is deleted, `base.html` has no fallback wrapper, and the console-only rules were removed from the storefront's
  `style.css` (163 lines; the storefront does not load them).
- **Files:** every template under `shop/templates/shop/manage/`, `console.css`, `shop/static/shop/css/style.css`,
  `shop/tests_paid_order_pipeline.py` (two notes now check the banner classes).
- **Verified:** full suite OK; the order page looked at in the built-in browser. Text on every page is unchanged apart from
  the Printful buttons (phase 2).
- **Deploy note:** `python manage.py collectstatic --noinput`, then restart; and see the phase 2 note about the migration.
- **Follow-ups:** the owner's check of the real console on a phone (the photo, the contrast of small text over it) and
  whether to remove the unused Printful routes.

---

## 2026-11-18 — Console redesign, phase 2: listings, the editor, one Printful action, versions (nothing deployed)

- **What:** (1) The Listings page and the listing editor are in the glass look. The status dropdown is kept, restyled.
  (2) **Quick-create:** a Front and a Back slot take dropped or chosen files; front plus back makes a shirt with the
  back design as its back print (and a sticker of the front), a back alone makes a back-printed shirt, several fronts
  make one listing each; the template can be chosen and the sticker left out. (3) **One Printful action** replaces Match
  sizes, Send, Re-send and Refresh sizes: it sends, or builds the new version when the listing is already there, matching
  sizes first when needed, and the page then checks for Printful's preview by itself (20 s, up to five times, read-only,
  only after you press Update). (4) **Versions:** products are named `Title 1.0.0` (whole listing . front print . back
  print) so the old one to delete is easy to find; see `docs/CONSOLE_DESIGN.md`. In-place update was researched: possible
  in Printful's v1 API but unverified, so not used.
- **Migration:** `shop/migrations/0019_listing_versions.py` adds five columns to listings (version numbers and the sent
  front/back fingerprints). Additive, with defaults. **Back up the database before running `migrate` on the live one.**
- **Files:** `tshirtbrand/core/catalogue` (`Version`, `next_version`, `product_name`, `ProductDesk.send`),
  `tshirtbrand/adapters/persistence/django_orm/listings.py`, `shop/models.py`, `tshirtbrand/entrypoints/console/listings.py`
  and `urls.py`, templates `listings.html`, `listing_edit.html`, `_preview_panel.html`, static `console.css`/`console.js`.
- **Verified:** full suite OK; new tests for the version rules, the update action (Printful stubbed, the old product never
  touched), the preview polling and quick-create; looked at in the built-in browser on the scratch database at phone and
  desktop width. Nothing contacted Printful.
- **Follow-ups:** phases 3 to 5. The old Printful routes (`match-printful-sizes`, `resend-to-printful`, `refresh-*`) still
  exist but have no buttons; remove them with the last phase.

---

## 2026-11-18 — Console redesign, phase 1: the glass shell, side bar and dashboard (nothing deployed)

- **What:** the console is moving to the "glass" look from the design handoff (mountain photo, frosted bubbles, a floating
  side bar, light and dark). Phase 1 is the page skeleton and the dashboard: a side bar replaces the top bar (Dashboard,
  Listings, Orders, Money, Content, Setup; theme switch, Shop, Log out), messages become notices, and the dashboard is one
  revenue figure plus a compact row of the rest, with "needs you" items (orders waiting, unread messages) as a notice
  at the top. Pages not yet redesigned keep working inside one readable bubble (`console-legacy.css`, temporary).
- **Why:** the owner's request: the handoff look, phone first, more condensed. Later phases fold the listing page's
  Printful buttons into one action, restyle the status dropdown, rewrite the drop system, and convert the rest.
- **Files:** `shop/templates/shop/manage/{base,dashboard}.html`; new `shop/static/shop/console/*` (handoff stylesheets and
  script verbatim, `console.css`, `console.js`, `console-legacy.css`, the photo in two sizes); `docs/CONSOLE_DESIGN.md`
  and the handoff itself under `docs/design/`; `shop/tests_console_merge.py` (the nav test now checks the side bar).
- **Verified:** 798 tests OK; looked at in the built-in browser on a throwaway database (never `D:\TCData`) at desktop and
  phone width, light and dark. The photo is the owner's attached image; text contrast was not re-measured against it.
- **Deploy note:** `python manage.py collectstatic --noinput` before restarting (new static files).
- **Follow-ups:** phases 2 to 5 in `docs/CONSOLE_DESIGN.md`.

---

## 2026-11-18 — Step 9 of the restructure: ready for more than one server (nothing deployed)

- **What:** the two places two servers could both act on the same thing are now one atomic database update each:
  confirming a payment (`record_payment` only matches an order still awaiting payment, so a webhook delivered to two
  servers confirms the order and sends the email once) and approving an order (`claim_for_approval` moves it to
  Approved before anything is sent, so two clicks or two servers never submit the same order to the supplier twice;
  Approved is also the state a refused submission was already left in, so the failure path is unchanged). The
  boundary test now bars the core from the file system, clock, randomness, threads, sockets and SQLite, so it cannot
  quietly start assuming one machine. The cache is a setting (`CACHE_URL`, default per-process memory, same as
  before). `docs/ARCHITECTURE.md` has a table of what lives where and what a second server needs.
- **Not changed:** no storage move, no database move, no new service. Sessions, login lockouts and 2FA were already
  in the database; the only per-process state is the supplier catalogue cache, which is safe to lose.
- **Verified:** 798 tests OK, including tests that the second of two confirmations (and the second of two
  approvals) is refused at the repository and handled by the use case; no migrations.
- **Known gap:** two simultaneous reprints of one fulfilment create two replacements (curator-only, rare).

---

## 2026-11-18 — Step 8 of the restructure: the storefront and the webhooks are entry points

- **What:** `shop/views.py` (the whole public site) is now `tshirtbrand/entrypoints/storefront/` (`pages`, `catalogue`,
  `cart`, `checkout`, `customers`) and `tshirtbrand/entrypoints/webhooks/` (`payments`, `suppliers`: the payment
  confirmation, the print supplier's news and the signed artwork links the supplier fetches), each with its own URL
  table; `shop/urls.py` only composes the three entry points. Functions moved unchanged; each module's imports were
  rebuilt from what it uses. Which kinds of product get cards and pages in the shop grid and the sitemap is now a
  fact on the product kind (`on_storefront`, tees today) instead of a hard-coded "tee" in two places.
- **Not moved:** every public path, including `/webhooks/stripe/`, `/webhooks/printful/<token>/` and the artwork
  links, is unchanged (a test pins them), so nothing registered at Stripe or the print supplier needs touching.
- **Verified:** 792 tests OK; a URL-table test for the public site and the webhooks; the boundary test applies the
  same rules to these modules (core only through `api`, no vendor SDKs, no image library, no Stripe wire names);
  no migrations.
- **Follow-ups:** the supplier webhook's secret in the URL still comes from `shop/printful.py` (it is derived from the
  site secret; moving it means choosing how the supplier registers its URL); templates stay in `shop/templates/`.

---

## 2026-11-18 — Step 7 of the restructure: the console is its own entry point, one module per area

- **What:** the 1,300-line `shop/console_views.py` and the order desk in `shop/manage_views.py` are now
  `tshirtbrand/entrypoints/console/`: `dashboard`, `listings`, `catalogue_setup` (templates and collections), `money`
  (pricing and books), `content` (inbox and pages) and `orders`, with the console's URL table in `urls.py` (still
  included under `/manage/` and at the root of the private console host; every URL name is unchanged). Each function
  moved unchanged. The imports were rebuilt from what each module really uses, so a module can be read, replaced
  or redesigned without the others. The one place the console touched an image library directly (checking an
  uploaded file is a real image) now goes through the image tool port, so the console imports no vendor library at
  all. The boundary test now covers the console modules as entry points (core only through `api`, no adapters, no
  SDKs) and the earlier ratchets follow the files to their new homes.
- **Why now:** the new console design is a charter still to come. When it arrives it replaces these modules (and
  their templates) against the same use cases; nothing outside the console needs to change.
- **Verified:** 787 tests OK, including a new URL-table test (every name still exists and reverses, every view is
  served from a console module); no migrations; no template or behaviour change.
- **Left alone on purpose:** templates stay in `shop/templates/shop/manage/` until the redesign; the console's
  display queries still read the models directly (read-side only; a reporting port can follow if wanted).

---

## 2026-11-18 — Step 6 of the restructure: listings and orders live behind repository ports

- **What:** the last business sequencing that wrote the database directly now runs in the core against ports.
  `tshirtbrand.core.catalogue.ProductDesk` (send a listing to the supplier, re-send it as a new product, read
  previews and sizes back) works on a plain `ListingView` through a `ListingRepository`; the rules it uses (product
  and variant ids, matching a listing's sizes to the supplier's variants by its own colour without guessing,
  first send moves draft to hidden) are pure functions beside it. `OrderDesk` gained `place_order` (a cart becomes
  an order awaiting payment, totalled in the core), `confirm_payment` (idempotently promote the order a payment is
  for) and `remember_checkout_session`. The ORM sides are `adapters/persistence/django_orm/{orders,listings}.py`,
  the only code that reads and writes those tables for the use cases; `bootstrap.get_product_desk()` /
  `get_order_desk()` wire them. `shop/listing_sync.py`, `shop/payments.py` and `shop/fulfillment.py` are now thin:
  Django objects in, use case, refreshed Django objects out. No behaviour change.
- **Deliberately not done:** the `printful_*` / `stripe_*` column names are unchanged. Renaming them means a
  migration against the live database, which the plan reserves for a step the owner has backed up and approved; the
  adapters are now the only place that knows those names, so the rename is a one-file job when wanted.
- **Files:** new `tshirtbrand/core/catalogue/{ports,usecases}.py` (+ listing view and matching rules in `model.py`),
  `tshirtbrand/adapters/persistence/django_orm/listings.py`; extended `core/ordering`, `adapters/persistence/.../orders.py`,
  `bootstrap.py`; reworked `shop/listing_sync.py`, `shop/payments.py`.
- **Verified:** 783 tests OK. Core tests run `ProductDesk` and the new order use cases over in-memory stores and the in-memory
  supplier/gateway; persistence tests pin what the ORM adapters promise (copying cart lines, appending notes,
  partial updates, clearing stale ids, remembering what was sent); the existing suite passes untouched; a boundary
  test stops the wrappers writing the tables again; no migrations.

---

## 2026-11-18 — Step 5 of the restructure: the order pipeline is a use-case layer (`OrderDesk`)

- **What:** approving an order, sending it to the supplier, following the supplier's news, cancelling, refunding and
  reprinting are now `tshirtbrand.core.ordering.OrderDesk`, handed everything it touches: an `OrderRepository`
  (where orders live), a `LineSource` (order item -> supplier order line), a `Notifier` (tell the customer), the
  `Supplier` port and the `PaymentGateway` port. The status rules are pure functions beside it: the roll-up from
  fulfilment statuses to the order's, what each supplier event does to a fulfilment, who may be cancelled, whether
  an address is complete, the `TTS-00012-5` id we give the supplier. The Django side is
  `adapters/persistence/django_orm/orders.py` (the one place that reads and writes the order tables for these use
  cases) and `bootstrap.get_order_desk()` wires it. `shop/fulfillment.py` shrank to thin wrappers that hand Django
  order objects to the desk and refresh them, so the console, templates and webhook are untouched. The boundary test
  now also enforces that only the persistence adapter may import the shop app.
- **Fixed on the way:** when a supplier event didn't match a fulfilment by the supplier's order id, the fallback
  looked up a field that doesn't exist on the database table (`order__reference` is a property) and would have
  crashed the webhook; it now matches by the id we gave the order (`TTS-<order>-<fulfilment>`), checks it is that
  order's, and an event with a blank supplier id can no longer match some other unsent fulfilment.
- **Files:** new `tshirtbrand/core/ordering/`, `tshirtbrand/adapters/persistence/django_orm/orders.py`,
  `shop/tests_event_matching.py`; rewritten `shop/fulfillment.py`; `shop/orders.py` (`reference` from the core),
  `shop/manage_views.py`, `shop/payments.py` (the unused `refund` helper removed), `tshirtbrand/bootstrap.py`.
- **Verified:** ~40 core tests run every use case against an in-memory order book, the in-memory supplier and the
  in-memory payment gateway (no database); the existing pipeline, refund, reprint, cost and webhook tests pass
  with three retargeted at the new seams; 750 tests OK; no migrations.
- **Follow-ups:** orders are still created and promoted by `shop/payments.py` and `shop/cart.py` against the ORM
  (they move with the persistence step); the console views still read order tables directly for display.

---

## 2026-11-18 — Step 4 of the restructure: catalogue rules and pricing are pure code, with product kinds

- **What:** the pricing rule (landed cost = base + shipping; suggested price = landed x 2.5 rounded to whole dollars;
  margin; the under-2.0x guardrail) and the template warnings ("costs are $0", "over the tee ceiling", "no sizes")
  moved into `tshirtbrand.core.catalogue` as plain functions. A `ProductKind` (tee, sticker, sweatshirt, mug) now
  carries what is special about a product line: its label, its page-slug suffix (stickers get `-sticker`), its
  own price ceiling and, if it ever needs one, its own pricing rule. The Django models and the console ask the core
  instead of holding the numbers (`PRICING_MULTIPLIER`, `PRICING_GUARDRAIL` and `TEE_CEILING` are gone), and the
  Money page prints the live rule instead of a hard-coded "2.5". Adding a product line is now a new kind in one
  file; no supplier or payment code mentions a shirt. Behaviour is unchanged (same prices, same flags).
- **Files:** new `tshirtbrand/core/catalogue/`; `shop/models.py` (`ProductTemplate`/`Listing` pricing properties
  delegate; `kind`, `warnings`), `shop/console_views.py`, `shop/templates/shop/manage/money.html`.
- **Verified:** pure tests for the rule and the kinds (rounding, guardrail edge, unknown costs, unknown kinds); a
  test that the stored `ProductType` choices match the core kinds exactly so they cannot drift; the existing
  template, pricing and console tests pass untouched; no migrations.
- **Follow-ups:** the storefront still filters on "tee" in two places (moves with the storefront entry point,
  step 8); which kinds a given supplier can make is not modelled yet (arrives with the second real printer).

---

## 2026-11-18 — Step 3 of the restructure: payments are a port (Stripe is one adapter)

- **What:** checkout, the payment webhook and refunds now go through `tshirtbrand.core.payments`: a
  `PaymentGateway` port (`create_checkout`, `parse_event`, `refund`), plain values (`CheckoutRequest`,
  `PaymentEvent`, `RefundResult`) and `PaymentError`. Everything Stripe-shaped (line items in cents, the shipping
  rate and its 10-14 day estimate, `checkout.session.completed`, signature checking, the refund call) lives in
  `adapters/payments/stripe`; `adapters/payments/memory` is a second gateway that proves the port isn't Stripe-
  shaped. `bootstrap.get_gateway()` picks it; with no secret key, or while the tests run (`settings.TESTING`), the
  Stripe gateway is `simulated`: it never calls Stripe but still verifies a signed webhook. The key is now passed
  with each call instead of set globally. `shop/payments.py` keeps only the order work (create from cart, promote
  on payment, refund bookkeeping). The business rule for what a checkout line says and the free 10-14 day standard
  shipping is pure code in the core. Behaviour is unchanged.
- **Files:** new `tshirtbrand/core/payments/`, `tshirtbrand/adapters/payments/{stripe,memory}/`; reworked
  `shop/payments.py`, `shop/views.py` (checkout + webhook), `shop/manage_views.py` (refund message names the
  gateway), `tshirtbrand/bootstrap.py`; `stripe_ready()` became `payments.checkout_is_live()`.
- **Verified:** one contract test runs the same ~12 checks against both gateways (Stripe's SDK calls replaced by
  local stand-ins, webhooks signed locally; no network, no key); wire-format tests pin what Stripe is sent and read
  back; the existing checkout, webhook-replay, refund and shipping-estimate tests pass unchanged apart from
  raising `PaymentError`. The boundary test keeps the shop free of the Stripe SDK.
- **Follow-ups:** the `Order.stripe_*` columns keep their names until the persistence step; the webhook URL
  (`/webhooks/stripe/`) is unchanged so the Stripe dashboard setting needs no edit.

---

## 2026-11-17 — Step 2 of the restructure: print layout and image handling leave the models

- **What:** where a print sits on its print area is now pure code in `tshirtbrand.core.artwork`: `plan_layout`
  (scale + position preset + the real print-area size + the art's shape -> a `Layout` box, or None when the print
  is full size and centred), `print_signature` (the fingerprint that flags "changed since sent"), `aspect_of`
  (shape of the visible design) and the SVG size reader. Looking at and building image files sits behind an
  `ImageTool` port with a Pillow adapter (`adapters/imaging/pillow`), picked in `bootstrap.get_image_tool()`.
  `Listing` now answers `main_layout()`, `layout_for(...)` and `print_jobs()` with neutral objects; the
  supplier bridge turns those into neutral `PrintFile`s (composed link for raster art, a box for SVG), so the
  Printful-shaped `placement_payload` dicts and `print_file_entries()` are gone. The signed artwork link now
  carries a `Layout`. Behaviour is unchanged: same boxes, same fingerprints, same print file bytes.
- **Files:** new `tshirtbrand/core/artwork/`, `tshirtbrand/adapters/imaging/`; changed `shop/models.py`,
  `shop/supplier_bridge.py`, `shop/printful_delivery.py`, `shop/views.py`, `tshirtbrand/bootstrap.py`; removed
  `shop/print_files.py`; `docs/ARCHITECTURE.md`. Layout and image tests moved to the core/adapter (pure maths and
  fingerprint tests with a stub image tool; Pillow tests with generated images) and the shop tests now read
  neutral objects. The boundary test also keeps the models, views and bridge free of any image library and of
  the old names.
- **Verified:** full suite 654 tests OK; `makemigrations --check` reports no changes.
- **Follow-ups:** none for this step. The position bug itself is a Printful-side behaviour (it ignores `position`
  on store products, hence the composed file), and is still to be confirmed on Printful's own preview.

---

## 2026-11-17 — Step 1 of the restructure: the print supplier is a port (Printful is one adapter)

- **What:** everything the shop asks of its print supplier now goes through one neutral interface,
  `tshirtbrand.core.fulfilment` (`Supplier` port, plain dataclasses for catalogue lookups, products, orders and
  events). Printful's raw HTTP client, its canned mock and all of its wire formats (field names, nesting, event
  names, cost/tax parsing, preview extraction, US-production check) moved into `adapters/suppliers/printful`; a
  second, in-memory supplier proves the port isn't secretly Printful-shaped. `shop/fulfillment.py` (approve,
  cancel, refund, reprint, webhook events) and the new `shop/listing_sync.py` (send/re-send, previews, size
  match, catalogue) build neutral requests from the models and apply neutral results; `shop/supplier_bridge.py`
  does the model-to-neutral translation; `tshirtbrand/bootstrap.py` is the one place that picks the adapter.
  `shop/printful.py` shrank to settings wiring (`get_client`, webhook URL/token). No behaviour changed: the same
  requests go to Printful and the same pages render.
- **Files:** new `tshirtbrand/core/fulfilment/`, `tshirtbrand/adapters/suppliers/{printful,memory}/`,
  `tshirtbrand/bootstrap.py`, `shop/listing_sync.py`, `shop/supplier_bridge.py`; reworked `shop/fulfillment.py`,
  `shop/printful.py`, `shop/console_views.py`, `shop/manage_views.py`, `shop/admin.py`, `shop/views.py`
  (webhook), `shop/models.py` (`payload_for` asks the supplier for the print area); `docs/ARCHITECTURE.md`.
  Tests that checked Printful's wire format through the shop now check it in the adapter; the rest were
  retargeted at the new modules.
- **Verified:** 626 tests OK. One contract test class (`tshirtbrand/adapters/suppliers/tests_supplier_contract.py`)
  runs the same ~20 checks against the in-memory supplier, Printful over its canned mock, and Printful over real
  HTTP with the network replaced; extra tests pin Printful's exact request shapes (recipient, sync vs catalog
  lines, position box, auth header, error mapping, every webhook event). The boundary test now also fails if the
  supplier slice imports the vendor module or mentions a Printful wire name. No call was made to Printful or any
  credentialed service.
- **Follow-ups:** left for later steps (see ARCHITECTURE.md): webhook URL/token + `printful_webhook` command,
  `Listing.print_file_entries()` dict shape, `printful_*` model field names, a settings switch for the supplier.
  Not live until the site is restarted on the new code. Also: `gh` isn't installed here, so the GitHub repo
  couldn't be set to private from this machine; the owner has to do it in GitHub's settings.

---

## 2026-11-17 — Ports-and-adapters plan, package skeleton and boundary test

- **What:** the owner wants the app restructured so parts are independent and swappable (another printer, other
  product lines, more servers, a redesigned console) without rewriting the rest. Chosen shape: a strict core of
  pure Python per context, ports for everything external, adapters that implement them, thin entry points, and one
  composition root. Added `docs/ARCHITECTURE.md` (layout, the six rules, the per-slice recipe, migration order),
  the empty `tshirtbrand/` skeleton (`core`, `core/shared`, `adapters`, `entrypoints`) and
  `tshirtbrand/tests_architecture.py`, which reads the source and fails on any import that breaks the rules
  (core importing Django or a vendor SDK, contexts reaching past each other's `api`, adapters importing each other or
  entry points, entry points importing adapters). No behaviour changed; no existing code moved yet.
- **Files:** `docs/ARCHITECTURE.md`, `tshirtbrand/` (skeleton), `tshirtbrand/tests_architecture.py`.
- **Verified:** 567 tests OK (12 new: the real tree is clean, and each rule is shown to trip on throwaway code).
- **Follow-ups:** step 1 is the fulfilment supplier port (neutral inputs and outputs; Printful and the mock become
  adapters). Also noted: the GitHub repo is public (confirmed by an unauthenticated API call); the six commits through
  22b2874 were pushed on the owner's yes.

---

## 2026-11-16 — Print size and position now refer to the visible design, not the file's empty margin

- **What:** the owner replaced listing 5's front art (the TTB crest) and set it to 100%, "Upper right"; the
  preview showed it sized right but horizontally centered. Two causes, both in the layout maths and not in
  Printful: (1) at 100% the art spans the print area's full width, so left/right can't move it; (2) the file is
  a 1350 px canvas with the crest filling about a third of it, so even a smaller size parked the *canvas* in the
  corner and left the crest short of it. A composed print now crops the transparent margin (alpha >= 8) first,
  so "Size %" is the visible design's share of the print width and the position presets place the design itself.
  Art without transparency is unaffected. The plain 100%-centered case still sends the file as is.
- **Files:** `shop/print_files.py` (`visible_box`, `visible_size`, `compose`), `shop/models.py`
  (`Design.artwork_aspect` uses the visible size), `shop/tests_print_area.py`.
- **Verified:** 555 tests OK, including a padded PNG whose visible design lands exactly in its slot. NOT yet seen in
  Printful's preview.
- **Follow-ups:** try a size like 25-30% (the crest is then about 3-4 in wide) and re-send. This corrects the
  note in the 11-09 entry that margins count toward the size. The site restart supervisor is still stopped
  (see below), so this is not live until it is restarted.

## 2026-11-09 — Positioned prints are built into the print file; replace artwork; broken preview thumbnail

- **What:**
  1. *Placement.* The 10-29 fix did not work: with the real 1800x2400 area sent, Printful still centered the
     second print (listing 5, 60% upper right, shown centered on its own preview). Printful ignores a `position` on
     a store product's file. A positioned print is now built into the file: the link Printful fetches serves the
     art already placed at the chosen spot on a transparent 1800x2400 canvas (`shop/print_files.py`, served by
     the signed artwork link, the placement is part of the signed claims), sent with no `position`, so Printful
     fits the whole canvas to the area. Raster art only (PNG/JPEG/WebP); SVG art still goes with a `position`
     (best effort). "Size %" is a share of the art *file's* width, transparent margin included, so a design with
     a lot of empty canvas around it prints smaller than the number suggests.
  2. *Replace artwork.* An Artwork panel replaces the main design's file (in place; shared designs say so),
     and each additional print has a Replace artwork button (it gets a design of its own). The old file is removed;
     `Design.artwork_version` (migration 0018) is part of the print fingerprint, so a replaced file shows
     "Printful still has the old version". There was previously no way to change a design's art.
  3. *Preview.* Printful returns the bare host `https://files.cdn.printful.com/` as a product's thumbnail until it
     has drawn one; it showed as a broken image. Such URLs are now dropped, including from stored reads.
- **Why:** reported by the owner with screenshots: the print stays centered and small, there was no way to update
  the design, and the first preview image is broken.
- **Files:** `shop/models.py`, `shop/print_files.py` (new), `shop/printful_delivery.py`, `shop/views.py`,
  `shop/printful.py`, `shop/console_views.py`, `shop/urls.py`, `shop/admin.py`,
  `shop/templates/shop/manage/listing_edit.html`, migration `0018_design_artwork_version`, tests
  `tests_print_area.py`, `tests_replace_artwork.py` (+ expectations updated in `tests_multi_print.py`,
  `tests_print_positioning.py`).
- **Verified:** 551 tests OK, including serving the composed PNG (size, art at the chosen spot, transparent
  elsewhere), tampered/stale links refused, SVG fallback, replace flows, bad uploads. NOT yet verified against
  Printful: that its preview now shows the print where chosen (needs a Re-send and Refresh preview).
- **Follow-ups:** listings 3 (Jack-o) and 5 (Relativity) need Match sizes then Re-send; the "g3" marker makes
  both show the re-send banner. Old Printful products stay in the store to delete by hand.
- **Found, same day: the restart supervisor dies after 72 hours.** The scheduled task (made by
  `schtasks /create`) has Windows' default 72-hour execution limit, so it was killed (last result 267014) about
  Oct 19 and again about Oct 31. The site itself kept running, orphaned, which hid it, but nothing restarts it
  and `restart.flag` is ignored (the Nov 9 deploy was not picked up until the owner restarts the task).
  Fix is one administrator command setting the limit to none; recorded in README (Deployment). Not yet applied.

## 2026-10-29 — Positioned prints use Printful's real print-area size (second design no longer lands centered)

- **What:** the position of a non-default print (e.g. a small front design, "Upper left", 30%) was measured against
  an invented 1000x1000 square, so Printful ignored the offset and centered it. It is now measured against the
  placement's real print file, read from Printful's printfiles info (1800x2400 px for front and back on both
  Comfort Colors 1717 and Bella + Canvas 3001; cached an hour, falling back to 1800x2400 if the lookup fails), and
  the box keeps the artwork's own shape (read from the PNG/JPEG/WebP, or the SVG viewBox) instead of a square.
  "Size" means how wide the art runs across the area. A centered, full-size print is unchanged (no position
  sent). Listings sent before this with a positioned print now show "Printful still has the old version" so
  they get re-sent.
- **Why:** reported by the owner: the additional print always came out centered.
- **Files:** `shop/models.py` (`placement_payload`, `Design.artwork_aspect`, `Listing.payload_for`,
  `print_signature`), `shop/printful.py` (`print_area`, `RealPrintful.print_files`, mock),
  `shop/tests_print_area.py`, `shop/tests_multi_print.py` (expectations moved to the real area).
- **Verified:** the printfiles reply was read from Printful for products 586 and 71 (two approved read-only
  calls) and used as the test fixture; 15 new tests; full suite 531 OK. NOT yet verified: that Printful's own
  preview now shows the print where chosen. That needs a Re-send of Jack-o and a Refresh preview.
- **Follow-ups:** Jack-o must be re-sent (Match sizes, Re-send, Refresh sizes if prompted) to take effect; the
  old product stays in the Printful store to delete by hand. If the preview still looks off, Printful's
  `position` may be measured differently than assumed and I will read a sent product's `position` back.

## 2026-10-28 — A listing can be deleted from its editor

- **What:** a *Delete* panel at the bottom of the listing editor. Deleting removes the listing (sizes, images,
  additional prints) and, when nothing else uses it, the design and its private artwork file; artwork made only
  for an additional print goes with it. A design that has other listings stays. Refused for a **live** listing
  (unpublish first) and for one that has **been ordered**, because order history and reprints read the listing;
  hide it instead. Never calls Printful: if the listing was on Printful the message gives the product id to delete
  by hand.
- **Why:** there was no way to remove a draft or abandoned listing (e.g. the stray upload titled with a UUID).
- **Files:** `shop/console_views.py` (`listing_delete`), `shop/urls.py`, `shop/templates/shop/manage/listing_edit.html`,
  `shop/tests_listing_delete.py`.
- **Verified:** 10 new tests (artwork files confirmed removed, shared artwork kept, orders untouched); full suite 516 OK.

## 2026-10-28 — A listing can be switched to another shirt template

- **What:** the listing editor has a "Shirt (template)" dropdown (templates of the same kind only). Saving a
  different one points the listing at that template, sets base cost and shipping to the template's estimates
  (the retail price is left alone), and clears each size's *catalog* variant id (it belonged to the old
  shirt). The sizes' *order* ids are kept, so the product already on Printful keeps taking orders until the
  listing is re-sent. The existing "Printful still has the old version" banner appears; the steps are then
  choose color, Match sizes, Re-send to Printful. Nothing is sent to Printful by the switch itself. Refused
  (everything else on the form still saves) if the new template's default side clashes with an additional
  print. Also: size rows pasted from a spreadsheet (tab-separated) now parse on the template form instead of
  becoming one label with tabs in it.
- **Why:** the owner wanted to order a Bella + Canvas shirt and the upgraded one to compare; a listing was
  tied to the template it was created from.
- **Files:** `shop/console_views.py` (`_switch_template`, `listing_edit`, `parse_sizes`),
  `shop/templates/shop/manage/listing_edit.html`, `shop/tests_template_switch.py`.
- **Verified:** 12 new tests; full suite 506 tests, the one failure (helper text containing the Re-send
  wording on an unsent listing) fixed and the affected modules re-run green.
- **Follow-ups:** the "Bella Canvas tee" template's saved sizes contain stray tab characters from an earlier
  paste (e.g. `S<tab>28<tab>18`); re-save that template's sizes once. Costs on it are estimates ($13.92 +
  $6.00); check Printful's real price for the variant you pick.

## 2026-10-16 — Delivery estimate corrected to about 10–14 days

- **What:** the "about 7–9 days" published on Oct 10 came from Printful's estimate for TTS-00009 (Oct 12–14),
  which the owner has since learned is only when Printful *hands the package to the carrier*. UPS's own
  delivery window for that order is Oct 12–19, and Printful's shipped notice only arrived on Oct 13
  (day 8), so 7–9 days was too low at both ends.
- **Now says "about 10–14 days"** (roughly a week to make and hand to the carrier, then a few days in
  transit; an estimate, not a guarantee) in all three places that must agree: the live Shipping & Returns
  page (and its seed copy), Stripe's checkout delivery estimate (10–14 calendar days; was 7–9), and
  the Terms draft, whose CONFIRM note now records exactly what the figure rests on.
- **Judgement call, easy to change:** the lower bound is higher than the UPS window's 7 days because that
  window can't be met when the package wasn't handed over until day 8. It rests on one order; adjust it
  after the first several real deliveries (the number appears in `payments.py`, `seed_pages.py`, the live
  page and the Terms draft).
- **Files:** `shop/payments.py`, `shop/management/commands/seed_pages.py`, `shop/tests_shipping_estimate.py`,
  `docs/terms-of-service-draft.md`. Backup: D:/TCData/db-before-delivery-10-14.sqlite3.
- **Also confirmed today:** the new supervisor is running and the restart-request file works on the live
  app (file consumed, app replaced within seconds, site back, no errors).

---

## 2026-10-14 — Webhook confirmed working; a replaced failure no longer pins an order's status

- **Confirmed live:** after the webhook was registered (Oct 10), Printful's `package_shipped` event for
  TTS-00009 reached the site on Oct 13 and recorded the UPS tracking number on its fulfilment — the
  first real status event through the secured URL.
- **Bug found from that:** the order itself stayed "submitted". The first (failed) fulfilment, replaced by
  a successful reprint, was still in Problem, and the status roll-up deliberately won't advance an order
  while any fulfilment is in Problem — so the order, and its "shipped" email to the customer, would
  never have moved. A successful reprint now marks the failed attempt it replaces as cancelled
  ("Replaced by reprint #N"); a failed reprint, or a reprint of an already-shipped fulfilment, leaves the
  original alone.
- **TTS-00009 reconciled by hand:** failed fulfilment #6 cancelled, order set to Shipped. Set directly,
  not through the roll-up, so no email was sent (backup `D:\TCData\db-before-order9-rollup.sqlite3`).
- **Unplanned reboot test passed:** the PC restarted overnight (supervisor log 2026-10-14 00:47) and the
  scheduled task brought the app back within seconds with no one touching it; it runs unelevated, so it
  can be restarted without administrator rights.
- **Restarting without administrator rights.** The supervised app runs in the task's own sign-in
  session, and Windows refuses a normal `Stop-Process` on it (so code could not be deployed by anyone
  but an administrator). `deploy/run_server.ps1` now watches for `D:\TCData\restart.flag`: create the
  file and it stops waitress and starts a fresh copy within seconds. Tested on a spare port against a
  throwaway database (flag consumed, new process, log entries). Takes effect when the supervisor
  itself next starts (next boot, or an administrator's Stop/Start-ScheduledTask).
- **Not yet working:** `www.shopthetshirtbrand.com` doesn't resolve — the Cloudflare public hostname
  hasn't been added.
- **Files:** `shop/fulfillment.py`, `shop/tests_reprint_and_sync_ids.py` (+4 tests; suite 493).

---

## 2026-10-10 — Printful status webhook (secured) and Printful's mockup preview on the listing page

- **Webhook was never registered.** A read-only check showed Printful has *no* webhook configured, which is
  why TTS-00009 sat at "submitted" in the console while Printful had it in process with a shipment, and
  why no "in production"/tracking emails could ever be sent.
- **The receiving endpoint was open to anyone.** `/webhooks/printful/` accepted any POST with no check, and
  Printful's v1 webhooks aren't signed, so anyone could have marked orders shipped and triggered customer
  emails. It now lives at `/webhooks/printful/<secret>/`; the secret is an HMAC of `SECRET_KEY` (nothing
  new to store; rotating `SECRET_KEY` means registering again). The bare URL is gone (404), a wrong secret
  is a 404 that changes nothing.
- **`manage.py printful_webhook`** prints the URL; `--status` reads what Printful has; `--register` makes
  the one write. **Registered on 2026-10-10** with the owner's approval, for package_shipped,
  package_returned, order_failed, order_canceled, order_put_hold and order_updated, and confirmed by a
  read-back ("Matches this site: yes"). Events only flow from now on: an order that already shipped
  (TTS-00009) won't update until Printful sends another event for it.
- **Mockup preview.** A connected listing now has a "How it looks on Printful" panel: Printful's own render
  of the art on the shirt (its product thumbnail plus the `preview` file of the listing's colour), so
  placement, size and colour can be checked before listing. It is captured from the product reads that
  already happen (Send, Re-send, Refresh sizes) at no extra call, plus a "Refresh preview" button (one
  read, on click). Only https images are kept; fields are defensive about Printful's reply shape.
- **Verified against real data (2026-10-16, one approved read of Jack-o's product):** the reply has the
  shape the extraction expects. `sync_product.thumbnail_url` is present, and every variant carries its
  art files (`default` = front, `back`) plus one hidden `preview` file with a `preview_url` that is
  Printful's mockup. Only the thumbnail and the `preview` file are used; the art files are skipped. The
  test fixture now mirrors that structure (including the back file). Not checked: whether the single
  `preview` image shows both print areas — look at the panel after pressing Refresh preview.
- **Files:** `shop/printful.py`, `shop/views.py`, `shop/urls.py`, `shop/console_views.py`, `listing_edit.html`,
  `style.css`, `shop/models.py`, migration 0017, `management/commands/printful_webhook.py`,
  `shop/tests_printful_webhook.py` (13), `shop/tests_printful_preview.py` (18).

---

## 2026-10-10 — Found: waitress was stripping X-Forwarded-Proto, so Django never knew about HTTPS

- **What:** while checking the new `www.` redirect (it answered `http://`) a probe showed that
  waitress 3.x **drops `X-Forwarded-*` headers unless told which proxy to trust**. So the
  `SECURE_PROXY_SSL_HEADER` setting had never had any effect on the live site: `request.is_secure()`
  was always False. Nothing visibly broke (absolute URLs use `SITE_BASE_URL`; CSRF passes because
  the HTTPS origin is in `CSRF_TRUSTED_ORIGINS`), but anything keyed on the request scheme was wrong.
  `CF-Connecting-IP` is *not* stripped, so the login throttle's IP detection was unaffected.
- **Fix:** launch waitress with `--trusted-proxy=127.0.0.1 --trusted-proxy-headers=x-forwarded-proto`
  (in `deploy/run_server.ps1` and the README). Only the loopback connector can set it, which is the
  same trust the project already assumed. Verified with a probe app: header kept and
  `wsgi.url_scheme` becomes https, while a direct local request stays http.
- **Verified live** through the public domain: `www.` now redirects to `https://`; a token-bearing
  form POST succeeds, one without a token gets 403, and the log is clean.
- **Guard:** `shop/tests_deploy_flags.py` fails if the supervisor script or README lose the flags.
- **Operational note:** any hand-written launch command must include the flags too.

---

## 2026-10-10 — Fonts are self-hosted: visitors' browsers no longer contact Google (sub-agent, reviewed)

- **What:** every page loaded Oswald and IBM Plex from fonts.googleapis.com / fonts.gstatic.com, so
  each visitor's browser contacted Google (and the Privacy page had to say so). The nine faces the
  site actually uses (Oswald 400/500/600/700, IBM Plex Sans 400/500/600, IBM Plex Mono 400/500;
  latin subset; 148 KiB in total) now live in `shop/static/shop/fonts/` with their SIL OFL licence
  texts, declared with `@font-face` (same family names, `font-display: swap`, latin `unicode-range`)
  and fingerprinted by the static pipeline (long-lived cache). The Google links are gone from every
  template including the console and the 404/500 pages; the main heading face is preloaded.
- **Source:** the only downloads were the nine woff2 files and three licence files from jsDelivr's
  mirror of the `@fontsource` packages, as approved. Each file was checked to be a real WOFF2.
- **Privacy page:** the "Google Fonts" bullet was removed from the seed copy and from the live page,
  with its last-updated date refreshed.
- **Deploy note:** a template that references a newly added static file needs `collectstatic` run
  *before* the app restarts, or pages 500 on the missing manifest entry (21 tests showed exactly
  this until it was run).
- **Not verified:** the look of bold text. Plex Sans/Mono have no 700 face, so the browser picks the
  nearest or synthesises it; the old Google request had the same weights, so it should match.
- **Files:** `style.css`, `base.html` (public and console), `404.html`, `500.html`, `seed_pages.py`,
  `README.md`, `shop/tests_fonts.py` (11 tests), 12 files in `shop/static/shop/fonts/`.

---

## 2026-10-10 — www.<domain> redirects to the bare domain

- **What:** `www.shopthetshirtbrand.com` had no route, so it simply failed. `HostRoutingMiddleware`
  now answers a `www.` host with a permanent redirect (301; 308 for non-GET so a POST keeps its
  method) to the same path and query on the bare domain. It runs before host validation, so `www`
  does not need adding to ALLOWED_HOSTS, and it only ever redirects to an exact ALLOWED_HOSTS entry
  (a crafted Host header can't pick the destination). The private console host is never redirected.
- **Still needs the owner:** in Cloudflare, add `www.shopthetshirtbrand.com` as a public hostname on
  the same tunnel (service `http://127.0.0.1:8000`), which also creates its DNS record.
- **Files:** `shop/middleware.py`, `shop/tests_www_redirect.py` (10 tests).

---

## 2026-10-10 — Rights notes per design; TTS-00009's real cost recorded

- **Rights record (private).** Each design now has: where the artwork came from (original /
  commissioned / licensed / public domain / AI / other / not recorded), the date a conflict search was
  done, and free-text notes (source files, licence terms, receipts, what was searched). Edited in the
  listing editor's Design panel; never shown on the public shop (a test checks the notes can't leak).
  A live listing without a recorded origin *and* a dated search gets a quiet nudge, and the Listings
  list marks it "rights not recorded". This is the evidence behind the Terms' ownership promise.
  Migration 0016. Existing designs start as "not recorded".
- **TTS-00009's real Printful cost recorded** (one approved read-only lookup of order 179489366):
  subtotal $21.55 + shipping $4.95 + tax $1.60 = **$28.10**. The order sold for $27.00, so it lost
  $1.10 before Stripe's card fee. Jack-o's cost inputs ($21.55 base, $6.00 shipping est.) were already
  accurate; the listing now sells at $30.00, which leaves roughly $1.90 before Stripe's fee and is
  flagged below the 2.0× guardrail. Pricing is the owner's decision; nothing was changed.
- The same lookup showed the order "in process" at Printful with a shipment already created, while
  the console still said "submitted": Printful's status webhook is not reaching the site (or is not
  registered). Checking/registering it is a Printful read + write and needs the owner's approval.
- **Files:** `shop/models.py`, `shop/console_views.py`, `listing_edit.html`, `listings.html`,
  migration 0016, `shop/tests_design_rights.py` (11 tests).

---

## 2026-10-10 — Console login throttling and real backups (built by sub-agents, reviewed and merged)

- **Login throttling.** Repeated failed staff sign-ins are locked, at both the password step and the
  second-factor step. Defaults: 5 failures per username or 15 per client IP within 15 minutes; a lock
  ends 15 minutes after the last real failure, so the owner can never be locked out for good. A locked
  attempt is refused before the password is evaluated, and hammering a locked account can't extend
  it. Unknown usernames are counted and answered identically (no user enumeration). Failures live in
  the database (`FailedLogin`, migration 0014) so a lock survives a restart. Behind the Cloudflare
  Tunnel the real IP is read from `CF-Connecting-IP`, only when the connection itself is loopback.
  Owner escape hatch: `python manage.py clear_login_lockouts [--username NAME]`; off switch:
  `LOGIN_THROTTLE_ENABLED=false`. Known limit: an attacker who knows the username can nuisance-lock
  the owner out of *new* sign-ins (existing sessions are unaffected).
- **Backups with a tested restore** (`deploy/backup.py`, README "Backups"). Online SQLite copy of the
  database plus `private_media`, integrity-checked, with a manifest of row counts and file checksums;
  keeps the newest 14; `--verify` restores to a temp folder and compares; `--restore-to` refuses to
  overwrite anything. `.env` and logs are never copied. A first real backup was taken to
  `D:\TCData\backups\` and independently re-verified (PASS). **Not yet scheduled** (needs the
  owner's password) and **a copy on the same disk is not disaster-proof**.
- Migration numbering: both branches added a 0014; the supplier-costs migration was renumbered to
  0015 and re-parented before anything was applied to the real database.
- **Verified:** 423 tests on the merged result; the backup re-verified by hand; the throttling code
  read in full before merging.

---

## 2026-10-10 — Books now use Printful's real charge, and show the sales tax it billed

- **What:** the owner pointed out that Printful charges *them* sales tax, and that the tax they
  collect from customers is a separate matter. "Supplier cost" was only an estimate (the listing's
  hand-typed base cost), so neither was visible.
  - Each fulfilment now stores what Printful actually billed (`supplier_cost_actual`) and the tax in
    it (`supplier_tax`, tax + VAT), read from the reply to "create order" — no extra Printful call.
    A zero or unparseable total is ignored rather than recorded.
  - `Order.supplier_cost` uses the recorded charges (a billed reprint counts again) and falls back to
    the estimate; margins and the Books page follow. The Books page shows how many orders are still
    estimated, a new "Sales tax Printful charged you" tile (already inside supplier cost), and
    relabels collected tax "owed to the state — not income, not in Net".
  - Listing editor: Base cost label now reminds you to include any tax Printful charges you.
- **Not done (needs the owner):** order TTS-00009 was submitted before this existed, so its real cost
  is not recorded (one read-only Printful lookup would fill it). Collecting tax from customers needs
  Stripe Tax set up and registrations in place first; `STRIPE_TAX_ENABLED` stays off until then.
- **Files:** `shop/orders.py`, `shop/fulfillment.py`, `shop/console_views.py`, `money.html`,
  `listing_edit.html`, migration 0014, `shop/tests_supplier_costs.py` (13 tests).

---

## 2026-10-10 — Exact legal name, and the Terms decisions the owner settled

- **Legal name set exactly as given:** "The Tshirt Brand LLC" (previously "L.L.C."). Changed in
  the `SHOP_LEGAL_NAME` default (footer, emails), the seed pages, the live Privacy and Terms pages,
  and the Terms draft. PO Box 1403 confirmed as the published mailing address.
- **Terms draft:** cancellation (only before production starts) and returns (30 days from delivery)
  accepted as written, so those markers are gone. Still open: sales tax (below), dispute venue,
  artwork ownership after IP clearance, a lawyer's review.
- `.claude/worktrees/` added to `.gitignore` (sub-agent working copies).

---

## 2026-10-10 — Terms of Service draft, a real delivery estimate, stale orders cleared

- **Terms of Service draft** (`docs/terms-of-service-draft.md`, also a DRAFT page in the
  console titled "Terms of Service (draft)": not live, not in the footer, 404 publicly).
  Fifteen sections written to match what the shop actually does (US-only shipping,
  every order held for approval, made to order, 30-day defect policy). Anything that is a
  business decision is marked `[CONFIRM]` rather than invented: cancellation policy,
  return-window start, entity/address, dispute venue, artwork ownership after IP clearance,
  and **sales tax**. The live "Terms" page is unchanged until a reviewed version replaces it.
- **Sales tax gap noted, not fixed:** `STRIPE_TAX_ENABLED` is off, so no tax is added, yet the
  live Shipping page says tax is calculated at checkout. Needs a business decision.
- **Delivery estimate:** the curator supplied a real figure (an order placed Oct 5, estimated
  delivery Oct 12–14 = 7–9 days). The Shipping & Returns page now says orders arrive "about
  7–9 days" (replacing "a few days") and the seed copy matches. Stripe's checkout estimate was
  hard-coded "3–8 business days" (earlier than reality); it now says 7–9 calendar days.
  This rests on one order; widen it if real deliveries run longer.
- **Cleanup:** stale unpaid test orders TTS-00005 and TTS-00006 deleted (checked: no email,
  no payment, no fulfilments; backup `D:\TCData\db-before-terms-draft.sqlite3`).
- **Files:** `docs/terms-of-service-draft.md`, `shop/payments.py`,
  `shop/management/commands/seed_pages.py`, `shop/tests_shipping_estimate.py`.

---

## 2026-10-05 — Second Jack-o order also failed: its sizes still had no ids

- **What:** a new paid order (TTS-00009) was approved but never reached Printful: the
  same "no Printful variant" failure. The previous day's fix only applies to listings
  sent *after* it; Jack-o had been sent before, and its sizes still had no Printful ids.
  - With the curator's go-ahead, one read-only request (GET sync product 477732182)
    showed Printful names Jack-o's variants exactly as the matching code expects
    (`<external_id>::M`, size and color fields present), with sync ids S 5539558975,
    M 5539558979, L 5539559080. These were written to the three sizes directly (after
    checking each against the stored catalogue id; backup
    `D:\TCData\db-before-jacko-ids.sqlite3`). TTS-00009's order line now builds
    (`sync_variant_id` 5539558979); the retry is the curator's to press.
  - **New warning:** a listing that is on Printful but has a size with no Printful id
    now shows "Orders for this listing will fail" at the top of its editor page (and
    suggests hiding it if it's live). Local check only. This was a silent trap: a live
    listing could take real payments it could not fulfil.
- **Files:** `shop/console_views.py`, `listing_edit.html`, `shop/tests_reprint_and_sync_ids.py`.
- **Verified:** 350 tests; order line for TTS-00009 built from the real database.
- **Known gap:** the warning only catches *blank* ids. The Wanderer still holds ids from
  its previous Printful product (non-blank, wrong) until "Refresh sizes from Printful" is
  pressed on it.

---

## 2026-10-04 — Reprint crashed: sent listings never got Printful's size ids

- **What:** the curator's reprint of order TTS-00008 (the new "Jack-o" shirt) kept
  landing on the error page. Three defects, two of them mine:
  1. **Sent listings had no size ids.** Printful's reply to "create product" is a
     short summary with no per-size ids, so `sync_listing` stored none. Orders need
     them (`_line` refuses to build a line without one), so the order failed at
     approval. Worse, on a *re-send* the sizes kept the **previous product's** ids,
     so an order would have been made from the old shirt (The Wanderer is in that
     state until its ids are refreshed). `sync_listing` now clears the old ids and
     reads the new product back (a read-only call on the product it just created)
     to store each size's id; if that read fails the sizes stay blank, never stale.
     Send / Re-send now warn when any size is left without an id.
  2. **Reprint crashed instead of reporting.** `reprint()` created the new
     fulfilment first and built the order lines after, outside its error handling.
     It now builds the lines first (nothing is created if that fails), the view
     shows the reason, and a reprint Printful itself refuses is reported as such
     rather than as "created". A successful retry of an order stuck at "approved"
     now moves it to "submitted".
  3. **Stray rows.** Each crashed reprint left a "pending" fulfilment. Fulfilments
     #4 and #5 on TTS-00008 were marked cancelled (backup:
     `D:\TCData\db-before-reprint-cleanup.sqlite3`); nothing had reached Printful.
- **Files:** `shop/printful.py`, `shop/fulfillment.py`, `shop/manage_views.py`,
  `shop/console_views.py`, `shop/tests_reprint_and_sync_ids.py` (16 tests).
- **Verified:** 346 tests. With the old code restored, 11 of the 16 new tests fail,
  including the exact crash and the stale-id case.
- **Follow-ups:** the existing listings still hold no (Jack-o) or stale (The Wanderer)
  size ids until the curator presses "Refresh sizes from Printful" on each; the live
  app needs a restart to pick up this fix.

---

## 2026-10-03 — Reorder a listing's images (and choose the cover)

- **What:** images could be added and deleted but never reordered. Each image in
  the editor's Imagery section now has ← / → buttons and a "make cover" link; the
  first image is labelled Cover. The order is exactly what shoppers see in the
  carousel, and the first image is also the picture on the shop tile, in the cart
  and on the landing card (`Listing.primary_image`). Plain buttons rather than
  drag-and-drop, since those work reliably on a phone.
  - The whole set is renumbered 0..n-1 on every move, which also heals duplicate
    sort values (the old mock button created rows that all had 0).
  - New uploads now go to the end of the current order (they used `count()`, which
    could collide after a delete or move; a first upload into an empty listing
    starts at 0). Several files in one upload each get their own place.
  - Moving, adding or deleting an image returns to the Imagery section.
- **Files:** `shop/console_views.py` (`image_move`, `listing_add_image`,
  `image_delete`), `shop/urls.py`, `listing_edit.html`, `style.css`,
  `shop/tests_image_order.py` (18 tests).
- **Verified:** 330 tests (including that the public carousel and the cover follow
  the new order); and a real click in a browser against a scratch instance.

---

## 2026-10-03 — Color picker with Printful's real swatches, photo and link

- **What:** the listing editor's color field is now a dropdown whose options each
  carry a circle in Printful's own color value (a split circle for two-tone
  colors). Picking a color shows Printful's photo of that color on the blank and a
  "See this color on Printful" link that opens the blank's Printful page with that
  color selected.
  - New `printful.catalog_color_options()`, built from the variants already
    fetched for the old color list (no extra Printful call). Hex values and image
    URLs from the API are validated (six hex digits; https only) before they reach
    a style attribute or `<img>`; tests cover hostile values.
  - The link is *constructed*, not looked up (`dashboard_product_url`): Printful's
    API doesn't publish page URLs, so it follows the pattern of a real dashboard
    link the curator pasted (`/dashboard/custom/mens/t-shirts/<title-slug>?color=`).
    Tees only. If a link ever 404s, the title-slug rule needs adjusting.
  - An existing color that isn't a real Printful color is kept and flagged, as
    before. The plain text field remains the fallback when Printful is unreachable.
- **Files:** `shop/printful.py`, `shop/console_views.py`, `listing_edit.html`,
  `style.css`, `shop/tests_color_swatches.py` (new), `tests_print_positioning.py`.
- **Verified:** 312 tests; and in a real browser against a scratch instance (own
  database, mock Printful): the menu opens with an exact-color circle per option,
  picking updates the hidden field, trigger swatch and link, and Save stores it.
  The same run added a front print area through the new print-areas panel.
- **Not verified:** against real Printful data. The code expects `color_code`,
  `color_code2` and `image` on each catalogue variant; if Printful names them
  differently, colors show without circles/photos (nothing breaks).

---

## 2026-10-03 — "Generate mockups" no longer touches the real Printful

- **What:** found in the server log: someone pressed Generate mockups and it sent
  the live Printful account a create-product request with no variants (the stub
  fell through to the real client). Printful refused it ("No product variants"),
  so nothing was created, but it was a real write and it crashed the page.
  Now, with the real client, the button is hidden and the endpoint refuses
  without contacting Printful; only the local mock can fabricate mockups. Also
  fixed an older dev-only crash where the mock's file-less image rows broke the
  listing page.
- **Also:** `deploy/run_server.ps1` now lets cmd.exe do the log redirection;
  PowerShell 5.1's own redirection wrote UTF-16 into the logs. Takes effect when
  the supervisor next starts (next boot, or stop/start the task).
- **Files:** `shop/console_views.py`, `listing_edit.html`, `deploy/run_server.ps1`,
  `shop/tests_paid_order_pipeline.py`.
- **Verified:** 295 tests; the new launch line was run on a spare port and served
  requests with a readable log.

---

## 2026-10-03 — Several print areas on one shirt (large back + small front)

- **What:** a listing could only ever have one print. It can now carry a main
  print plus additional print areas, each with its own artwork, size and
  position, e.g. a large back print and a small front design.
  - New `ListingPrint` model (migration 0013): placement (front/back), optional
    own `Design` (blank = same artwork as the main print), size, position. The
    extra artwork reuses the existing private-artwork system, so signed links,
    console-only viewing and upload validation work unchanged. The main print
    stays on the Listing fields as before.
  - Listing page: new "Additional print areas" panel (add with an upload or an
    existing design, edit size/position, remove). Removing a print deletes
    artwork that was uploaded just for it, never one a listing or another
    print still uses. Clashes (two prints on one side) are refused, and an
    extra that ends up on the main print's side is skipped when sending.
  - Both sync (Send / Re-send) and orders for unsent listings now send every
    print area. The listing records a fingerprint of the layout when sent, and
    the "Printful still has the old version" banner now also fires when a
    print area's side, size, position or artwork changes (before, only the
    main print's side was tracked).
  - New "Upper left" / "Upper right" position presets for chest-style prints
    (as you look at the shirt). Position boxes are now kept inside the print
    area; before, e.g. "Higher" at 100% could produce negative coordinates.
- **Files:** `shop/models.py`, `shop/printful.py`, `shop/fulfillment.py`,
  `shop/console_views.py`, `shop/urls.py`, `listing_edit.html`, migration 0013,
  `shop/tests_multi_print.py` (34 tests).
- **Verified:** 291 tests, all mocked; nothing was sent to Printful.
- **Not verified (flagged):** the position/size numbers use a normalized square
  rather than Printful's real print-area size, and the box is square whatever
  shape the artwork is, so a non-square design may come out stretched or
  offset. Check the product preview on Printful after Re-send before selling
  a non-default size/position. Reading Printful's real print-area sizes would
  fix this (one read-only call; needs the curator's OK). Printful also bills
  each print area, so base cost needs raising by hand.

---

## 2026-09-29 — The app now auto-restarts after a reboot, sleep or crash

- **What:** until now, only Cloudflared (already a Windows service) survived a
  reboot; waitress had to be started by hand every time, which meant the site
  stayed down until someone noticed and ran the PowerShell block. Added
  `deploy/run_server.ps1`, a supervisor loop that sets `TCWEB_ENV_FILE`, starts
  waitress, and restarts it 5 seconds after it exits, forever; it refuses to
  start a second copy if port 8000 is already bound. A Windows Scheduled Task
  (`TShirtBrandWebsite`, set up by the curator with the command in README.md)
  runs it at startup, as the curator's own account (not SYSTEM or Local
  System), since the repo lives inside OneDrive and needs that account's sync
  context to read the files reliably.
- **Files:** `deploy/run_server.ps1` (new), `README.md`.
- **Verified:** killed the waitress process under a running supervisor and
  confirmed it noticed and relaunched the app within 5 seconds. Registering
  the scheduled task itself needs the curator's Windows password typed
  directly into `schtasks`, so that one step, and a real reboot test, are
  theirs to do and confirm.

---

## 2026-09-27 — Re-send button now looks inactive until sizes are matched

- **What:** the curator clicked Re-send to Printful with unmatched sizes; the
  server correctly refused, but from the button alone it looked like nothing
  happened. The button is now visibly muted (same look as a real `:disabled`
  button) whenever a size has no matched catalogue id, and clicking it in
  that state shows a small popup naming the unmatched sizes instead of
  submitting. The server-side refusal is unchanged — this is on top of it,
  not instead of it.
- **Files:** `shop/console_views.py` (context), `listing_edit.html`,
  `style.css` (`.btn--needs-match`, `.btn-popup`).
- **Verified:** 257 tests.

---

## 2026-09-25 — Changing a listing's shirt/color now reaches Printful

- **What:** the curator changed a template's shirt and a listing's color in the
  console and Printful didn't change. The console only edits the local copy;
  the Printful product is built once, at "Send to Printful", and nothing ever
  updated it. Also found: "Match sizes" and "Send" wrote into the same id
  field, so matching a listing already on Printful silently replaced the sync
  ids orders depend on (the same class of bug as the first failed order).
  - **Two id fields now.** `ListingSize.printful_variant_id` = the sync id
    Printful gave after sending (what orders use); new
    `printful_catalog_variant_id` = what Match sizes finds (what building a
    product uses). Matching no longer touches the sync ids. Migration 0012
    moves ids on never-sent listings to the catalogue field.
  - **Re-send to Printful** (connected listings): builds a *new* product from
    the listing as it is now and switches to it, with fresh external ids. The
    old product is deliberately not deleted; the console says to remove it by
    hand. Refuses until sizes are matched; a Printful failure leaves the
    listing on its old product.
  - **Out-of-date warning:** the listing records what it was sent as (shirt,
    color, placement); the page says "Printful still has the old version"
    when it has since changed. Listings sent before this get a gentle note.
- **Files:** `shop/models.py`, `shop/printful.py`, `shop/fulfillment.py`,
  `shop/console_views.py`, `shop/urls.py`, `listing_edit.html`, migrations
  0011–0012, tests (`tests_paid_order_pipeline.py` + updated older ones).
- **Verified:** 254 tests, all mocked; nothing was sent to Printful. The new
  external-id scheme for a second product is unverified against real Printful.
- **Follow-ups:** old Printful product(s) must be deleted by hand after a
  re-send. Orders already placed against an old product keep the old ids.

---

## 2026-09-25 — Legal-page corrections from an outside compliance read

- **What:** an outside review of the live site flagged wording that was wrong
  or looked unfinished. Fixed the clearly-wrong parts now (live pages + the
  `seed_pages` defaults); the rest is waiting on decisions (see follow-ups).
  - **Privacy:** "we do not log IP addresses ... or use third-party trackers"
    was not accurate: the *shop* stores no IPs (its visit log holds only
    referrer + campaign tag), but Cloudflare processes visitor IPs and every
    page loads fonts from Google Fonts. Reworded to say exactly that and added
    a "Services that handle data" list (Stripe, Printful, Cloudflare, email
    provider, Google Fonts). Replaced "last updated when published" with a date.
  - **Terms:** removed the public "have these reviewed before relying on them"
    line; added a last-updated date.
  - **Social:** the page listed placeholder handles; set to draft and hidden
    from the footer until real accounts exist (dropped from the seed too).
  - **Operating entity named** (curator supplied the name: The Tshirt Brand
    L.L.C.): footer, Privacy ("operated by ..."), a new "Who we are" section
    at the top of Terms, and every email footer (sender identity ahead of the
    postal address, per CAN-SPAM). New `SHOP_LEGAL_NAME` setting (env
    override; defaults to that name).
- **Files:** `shop/management/commands/seed_pages.py`; live `Page` rows
  (backup: `D:\TCData\db-before-legal-text.sqlite3`).
- **Verified:** live rows re-read after the update; seed file parses.
- **Follow-ups (need the curator's input, not guessed):** the operating
  entity's exact name/status for Terms, Privacy and footer; real production
  and shipping times for the shipping page (FTC mail-order rule); a fuller
  Terms of Service; textile-label check on the chosen blank; trademark/IP
  clearance for "I ski and I know things" and the brand name; self-hosting the
  fonts (removes the Google dependency); state sales-tax registration.

---

## 2026-09-25 — First real payment never reached fulfilment (webhook crash)

- **What:** a customer paid through Stripe but the order never moved past
  `pending_payment`, so nothing reached Printful. Two bugs on the path:
  1. **Webhook crash.** `fulfill_from_session()` called `.get()` on the
     event's session object; the installed stripe library (15.x) returns a
     `StripeObject`, not a dict, so every `checkout.session.completed` raised
     `AttributeError` and returned 500. Now converts with `.to_dict()` first.
  2. **Wrong Printful variant.** `_line()` sent the listing's Printful
     *product* id as `sync_variant_id`. It now sends the ordered size's own
     variant (`sync_variant_id` if the listing is synced, else the catalog
     `variant_id` plus the artwork link) and raises a clear "match sizes"
     error when a size has none — recorded on the order instead of a crash.
- **Not a bug, by design:** a paid order lands in **Awaiting approval** and
  only goes to Printful when the curator approves it in the console.
- **Files:** `shop/payments.py`, `shop/fulfillment.py`,
  `shop/tests_paid_order_pipeline.py` (new), `shop/tests_private_artwork.py`.
- **Verified:** new tests post locally HMAC-signed events through the real
  `construct_event` path (no network); with the fix disabled they fail with
  the exact production error. Full suite green.
- **Later same day:** first real Printful submit was rejected ("Sync variant not
  found") — the listing's stored size ids weren't real sync-variant ids.
  `sync_listing` now also reads Printful's nested `sync_product` reply shape.
  The listing's existing ids still need correcting from Printful (one
  read-only lookup, pending the curator's approval to run it).
- **Added (same day):**
  - **"Refresh sizes from Printful"** button on a connected listing: re-reads
    the product from Printful (read-only, curator-clicked) and stores each
    size's real sync-variant id, matching by our external id, size/color
    fields, or the variant name; never guesses when a size matches more than
    one variant. Fixes listings whose stored ids aren't real sync variants.
  - **Front/back per listing** (`Listing.print_placement`, migration 0009):
    overrides the template's placement; blank keeps the template's.
  - Console order page: a note on a healthy fulfilment (e.g. "Reprint of #1")
    now shows green (new `--good` token) instead of red; red is kept for
    fulfilments actually in `problem`.
  - **Refund now also cancels the Printful order.** Found by the curator:
    refunding only reversed the Stripe payment and left the print order
    live at Printful (which would print, ship and bill for it). Refund goes
    first (if Stripe refuses, nothing changes and a message is shown instead
    of a crash), then every unshipped fulfilment is cancelled at Printful. If
    Printful won't cancel (e.g. already in production) the refund stands and
    the console says to cancel it by hand. Refunding twice is a no-op.
  - **"Cancel on Printful" button** on each unshipped fulfilment, without
    touching the payment (for orders already refunded). New `cancelled`
    fulfilment status (migration 0010); Printful's own "order canceled"
    notice no longer flips a fulfilment we cancelled into a Problem.
  - **Customer tracking page no longer shows internal notes.** Supplier
    errors and reprint reasons (`Fulfillment.problem_note`) were visible to
    anyone with the order link; they are now console-only, and a fulfilment
    in `problem` reads "We're looking into it" instead of "Problem — needs
    attention".
  - **"Not made in the US" warning** on the listing page when Printful's
    variant data shows a product available outside the US only (the
    Stanley/Stella STTU169 blank was EU/UK-only, so a US order was routed to
    Europe). Reads data already fetched for the color dropdown (no extra
    call) and stays silent when Printful gives no availability info.
    Written against an assumed reply shape (list or mapping of regions);
    unverified against a real product with US availability.
- **Follow-ups:** the stuck order needs Stripe to re-send its event (below);
  the real Printful order submit is still untested against the live API.

---

## 2026-09-24 — Beta-launch cleanup; a real Stripe failure hardened

- **What:** three small pre-launch items, plus one real bug caught live:
  - Seeded the five launch content pages (About, Shipping & Returns,
    Privacy, Terms, Social) — previously 0 existed.
  - Deleted three stale `pending_payment` test orders with no email
    attached (harmless leftovers from checkout being clicked before it was
    gated, and from the incident below).
  - **A real production error, fixed:** the live site returned a raw 500 on
    `/checkout/` because `STRIPE_SECRET_KEY` had the *publishable* key
    pasted into it. Stripe correctly rejected the API call
    (`This API call cannot be made with a publishable API key`) — but the
    view had no handling for a configured-yet-failing Stripe, so the
    customer saw a crash page and an `Order` row was created and stranded
    (this is the same `pending_payment`-orphan shape the placeholder fix
    solved for "not configured", just reachable a different way: "configured
    but broken"). `checkout()` now catches any `stripe.StripeError`, deletes
    the order, clears the pending-order session key, and shows a plain
    "checkout hit a snag, your card was not charged" message instead.
- **Why:** found live, mid pre-launch setup, while wiring up the real keys.
- **Files:** `shop/views.py` (`checkout`), `shop/tests_checkout_placeholder.py`.
- **Verified:** 5 new tests (friendly message instead of a 500, no orphan
  order, session cleaned up, cart keeps its contents, a real success path is
  unaffected). Full suite green (198). The actual bad key is a `.env` value
  on `D:\TCData\` the curator fixes themselves — this entry only covers the
  code-side hardening.
- **Follow-ups:** the underlying key-swap in `.env` needs the curator to
  paste the real `sk_live_...` secret key over the current (incorrect)
  publishable-key value before checkout will actually work.

---

## 2026-09-23 — A code-level guarantee the test suite can't repeat the incident

- **What:** `settings.TESTING` (`"test" in sys.argv[:2]`, set once at settings
  load) is now checked first by both `shop.printful.configured()` and
  `shop.payments.stripe_ready()`. While it's true, neither ever reports a
  real key as usable, no matter what's actually in the environment — so
  `manage.py test` can no longer reach a real third-party API by accident,
  the way it did in the previous incident. This is a second, independent
  layer on top of no longer making `TCWEB_ENV_FILE` a permanent variable:
  even if the environment leaks again some other way, this closes the door
  at the code level instead of relying on shell hygiene alone.
- **Why:** asked for directly — turning the incident into a standing
  safeguard rather than just a one-time fix.
- **Files:** `config/settings.py` (`TESTING`), `shop/printful.py`
  (`configured`), `shop/payments.py` (`stripe_ready`); one existing test
  (`tests_checkout_placeholder.py`) updated to explicitly opt out of the
  guard (`TESTING=False`) for the one case that deliberately simulates
  "Stripe is configured."
- **Verified:** new `tests_testing_guard.py` proves the guard itself works —
  a real-looking key is refused while `TESTING` is on, and the same key
  would be accepted if the guard were the only thing changed (`TESTING=False`)
  — so this is locked in as a regression, not just asserted. Full suite green.

---

## 2026-09-23 — Print positioning, a real color dropdown, and a layout fix

- **What:**
  - **Placement** on the Templates page is now a dropdown of Printful's real
    placement keys (front, back, left chest, left/right sleeve) instead of
    free text.
  - **Print size and position** — new, simple per-listing controls (a size
    percentage and a Centered/Higher/Lower/Left/Right choice) let the
    curator adjust where the design sits within its placement area, without
    needing to know Printful's raw pixel coordinates. Both flow into the
    file entry `sync_listing()` and a real customer order send to Printful.
  - **Color** on the listing editor is now a dropdown of the linked
    Printful product's real colors (cached, shared with the size-matching
    lookup so it's one real fetch, not two) when a product is chosen;
    otherwise it's still the free-text field it was. An existing color that
    isn't one of the real options is kept, flagged, rather than silently
    dropped. A Printful hiccup falls back to the free-text field instead of
    breaking the page.
  - **The Catalogue setup page's tables** no longer stretch to the full
    width of a wide console window; `.table-wrap` is now capped and scrolls
    horizontally on narrow screens instead of overflowing.
- **An honest limit, flagged rather than glossed over:** the position sent
  to Printful (`area_width`/`area_height`/`width`/`height`/`top`/`left`) is
  a best-effort, self-consistent proportional shape — it has **not** been
  checked against a real Printful order or API response, since that would
  need a real API call (only made with the curator's own go-ahead from the
  console, or with the user's explicit yes, never on request from Claude
  alone). The always-safe case (100% scale, centered) needs no positioning
  fields at all and is unaffected. Confirming the exact payload against a
  real Printful response is a reasonable next step before relying on a
  non-default scale/position for a paying customer's order.
- **A separate bug found and flagged, not fixed here:** while wiring this
  up, `shop/fulfillment.py`'s `_line()` (real customer orders, not the
  "send to Printful" setup step) turned out to reference
  `listing.printful_product_id` (the whole product's id) as the Printful
  `sync_variant_id`, instead of the ordered size's own
  `ListingSize.printful_variant_id`. Flagged as its own task rather than
  folded in here, since it's a different code path (real order submission)
  that deserves its own focused fix and test.
- **Files:** `shop/models.py` (`PrintPlacement`, `PrintPosition`,
  `Listing.print_scale_pct` / `print_position` / `print_file_payload`,
  `ProductTemplate.print_placement` choices), migration `0008`,
  `shop/printful.py` (`catalog_colors`, cached `_cached_variants`),
  `shop/console_views.py`, `shop/templates/shop/manage/template_edit.html` /
  `listing_edit.html`, `shop/static/shop/css/style.css`.
- **Verified:** 25 new tests (payload construction and clamping for every
  position preset, the sync payload carries it, both console forms
  save/validate correctly, the color dropdown's real-options/fallback/error
  paths, and that the color and size lookups share one cached fetch). Full
  suite green (193).

---

## 2026-09-22 — Pick a real Printful blank and match its sizes, from the console

- **What:** the Templates editor now has a **search box** for Printful's real
  catalog (by name, model or brand — e.g. "Stanley Stella STTU169") instead
  of a bare numeric-ID field; picking a result fills in the product ID and
  a human-readable name (`ProductTemplate.printful_blueprint_name`, new,
  display-only). Once a template has a Printful product chosen, a listing
  using that template gets a **"Match sizes to Printful variants"** button
  on its editor: it looks up that product's real variants in the listing's
  color, and fills in the correct Printful variant id for every one of the
  listing's sizes automatically — the number `sync_listing()` actually needs
  to place a real order, which nothing in the console could set before this.
  A mismatch (unknown color, a size Printful doesn't have) reports exactly
  which sizes didn't match and lists the colors Printful really has for that
  product, rather than failing silently.
- **Why:** requested, after finding the ID fields on the Templates page were
  unused free-text placeholders with nowhere to get the real numbers from,
  and no way at all to set the per-size variant id `sync_listing()` needs.
- **A real, third-party API call, used deliberately:** the search box and
  the "Match sizes" button both make a real, read-only call to Printful's
  catalog using the account's live key — but only when the curator
  triggers it themselves, signed into their own console. Printful's full
  catalog (not searchable server-side) is cached for an hour so repeated
  searches don't refetch it.
- **Files:** `shop/printful.py` (`search_catalog`, `match_variants`,
  `list_catalog` on both the real and mock client), `shop/models.py`
  (`printful_blueprint_name`), migration `0007`, `shop/console_views.py`
  (`template_printful_search`, `listing_match_printful_sizes`),
  `shop/urls.py`, `shop/templates/shop/manage/template_edit.html` /
  `listing_edit.html` / `catalogue_setup.html` (shows the linked product) /
  `_printful_search_results.html` (new), `shop/static/shop/css/style.css`.
- **Verified:** 24 new tests, entirely against the local Printful mock
  (extended with a small real-shaped catalog and multi-color variants) —
  search matching/caching, color+size matching and its failure messages,
  both new views, and that a listing with no product chosen is told to set
  one rather than silently failing. Full suite green (163). A real,
  disclosed, one-off lookup against the live catalog (before this rule
  existed) confirmed Printful's actual data shape, including a `null`
  brand field on some products that the original search code didn't
  handle — fixed (`str(x or "")` throughout) before this shipped, so it
  won't crash the same way against the real catalog in use.
- **Follow-ups:** none blocking. `sync_listing()` itself is unchanged; it
  already sends whatever variant id is stored per size, so a real "Send to
  Printful" should now work end to end once a real order is actually
  placed against a matched listing (still untested against the real API,
  per the new rule below).

---

## 2026-09-22 — Incident: dev/test commands were silently reading the real environment

- **What happened:** `TCWEB_ENV_FILE` had been set as a *permanent* Windows
  environment variable so the real server always found its config. That was
  the mistake: a permanent env var is inherited by every shell, including
  the ones used for ordinary local development and to run the automated
  test suite. While it was set, `python manage.py test` and similar dev
  commands were silently reading the real `.env` — real `PRINTFUL_API_KEY`
  included — instead of the safe, mock-only local defaults. In practice this
  caused one batch of new, not-yet-reviewed tests to make about a dozen
  real, read-only GET requests to Printful's catalog API
  (`/products`, `/products/456`) during a test run, rather than hitting the
  local mock as intended. Nothing was created, changed, or ordered in the
  Printful account — every call involved was a read; no writes, no orders,
  no store changes — but it should never have reached the real API at all
  without being asked first, and is reported here in full rather than
  quietly fixed.
- **Fix:** removed `TCWEB_ENV_FILE` as a permanent environment variable.
  It's now set explicitly, only for the one command that needs it (starting
  the real server, or a one-off `migrate`/`collectstatic` against the real
  data) — see the updated **Deployment** section in `README.md`. Local
  development and the test suite now get the safe project-folder defaults
  (SQLite, the Printful mock) unless that one command explicitly opts in.
- **Files:** `README.md` (Deployment section rewritten); no application
  code changed by this entry.
- **Follow-ups:** the session's own shell history may still have the
  variable cached in an already-running process for its remaining
  lifetime; new shells no longer pick it up. Going forward, dev/test
  commands are run with an explicit empty override
  (`TCWEB_ENV_FILE=`) as a second layer of protection regardless.

---

## 2026-09-22 — Cursor tracking, and the console nav restructure

### Cursor shadow: true 1:1 tracking

- **What:** removed the trailing/easing entirely — the cursor shadow now sets
  its position directly from each `mousemove` event, with no smoothing loop.
  As real-time as the browser's own pointer events allow.
- **Files:** `shop/templates/shop/base.html`.
- **Verified:** full suite green (139, unaffected — JS-only).

### Console nav: 9 pages down to 5, with real merges (not just folders)

- **What:** per the design review discussion, the console's top nav is now
  **Dashboard · Catalogue ▾ · Orders · Money · Content** instead of nine
  flat links. "Catalogue" is the only actual dropdown (Listings, and a new
  **Setup** page); Money and Content are real merges, not just grouping:
  - **Setup** = Templates + Collections, one page, two sections.
  - **Money** = Pricing + Books, one page, two sections.
  - **Content** = Messages (inbox) + Pages, one page, two sections.

  Orders and Listings keep their own top-level slot — they're the two
  highest-traffic, most detailed pages and don't belong folded into
  anything. Every action that used to land back on one of the six old list
  pages (saving/deleting a template, publishing a collection, saving
  prices, logging an expense, etc.) now redirects straight to the right
  section of its merged page (e.g. `#pricing`, `#collections`) instead of
  the top. The six old bare URLs (`/manage/templates/`, `/collections/`,
  `/pricing/`, `/books/`, `/messages/`, `/pages/`) still work — they
  redirect to the right merged page/section — so nothing that already
  linked to them (including the intake page's "no templates yet" notice)
  had to change. The old, now-unused list templates were deleted; every
  create/edit/delete sub-page (template editor, collection editor, page
  editor, etc.) is untouched.
- **Why:** requested in the design review ("a simpler collapsible setup
  that connects related pages, cutting down on the amount of navigation
  needed"), refined in discussion to favor real page merges over just
  sorting the same nine pages into folders.
- **Files:** `shop/console_views.py` (`catalogue_setup`, `money`, `content`,
  and every redirect target updated), `shop/urls.py` (three new routes),
  `shop/templates/shop/manage/catalogue_setup.html` / `money.html` /
  `content.html` (new), `shop/templates/shop/manage/base.html` (the nav,
  now with one Alpine dropdown), `shop/static/shop/css/style.css` (dropdown
  + merged-section styling), six old list templates deleted.
- **Verified:** 13 new tests (each merged page shows both of its sections;
  every affected action's redirect lands on the right page and anchor; the
  old bare URLs still redirect correctly, including preserving `?show=` on
  the messages one; the nav shows exactly the five agreed destinations and
  correctly highlights the active one/group); updated 9 existing tests that
  asserted the old flat URLs/redirects (all in `tests_templates_intake.py`,
  `tests_landing_cards.py`, `tests_console_host.py`); full suite green
  (139). `collectstatic` run for the CSS.
- **Follow-ups:** none blocking. The merged pages are plain stacked
  sections for now (matching the "clean factory, still minimalist" brief);
  a further visual pass on density/layout is still open from the original
  review if wanted.

---

## 2026-09-22 — Follow-up from the design review: cursor lag, backdrop blur, swipe pacing

*Feedback on last round's work, not new review items.*

- **Cursor shadow felt delayed.** Not a latency artifact — the smoothing
  factor was too slow (~300ms to catch up to the real pointer). Tightened
  from a 0.18 to a 0.55 easing factor per frame; now reads as essentially
  real-time with just enough smoothing to avoid jitter.
- **The full-page blur behind the enlarged tile wasn't reading as blur.**
  Checked live: the backdrop genuinely did cover the whole viewport already
  (confirmed via its actual rendered size), but at 3px the blur was too weak
  to notice against mostly-flat dark backgrounds, so only the card's own
  stronger glass-panel blur was visible — which read as "a blurred box
  around the card, everything else normal." Strengthened to 10px, and the
  header now explicitly stacks above the overlay (it has its own solid
  background, so nothing to blur) so it stays sharp and usable — the "other
  than the nav bar" part of the request — while the rest of the page behind
  the card is now clearly blurred.
- **Slowed and smoothed the swipe-to-dismiss close animation** — 0.2s linear
  ease to 0.34s with a gentler ease-out curve, with the JS timing that hands
  off to the actual close action adjusted to match so it no longer cuts the
  animation off partway through.
- **Files:** `shop/static/shop/css/style.css`, `shop/templates/shop/base.html`,
  `shop/templates/shop/_overlay.html`.
- **Verified:** full suite green (123, unchanged — CSS/JS tuning only);
  `collectstatic` run and restarted; re-checked live.

---

## 2026-09-21 — Landing page shows collection cards, curator-controlled

- **What:** the landing page now shows a card per **live, curator-featured**
  collection — its centerpiece image is that collection's first live listing,
  and the card links to that collection's own section on `/shop/` (a real
  anchor, `#collection-<slug>`, now present on each collection's section
  there) rather than to an individual product. A new **"Show on landing" /
  "Remove from landing"** toggle on the console's Collections page controls
  which collections appear, in what order (`landing_sort_order`); a
  collection can be flagged while still hidden, with a warning that it won't
  actually show until published. If nothing is featured yet, the landing
  page falls back to today's small grid of individual live shirts, so it's
  never empty before any collection is set up.
- **Why:** requested in the design review, plus the follow-up request to let
  the curator choose which collections surface on landing rather than always
  showing all of them.
- **Files:** `shop/models.py` (`Collection.featured_on_landing`,
  `landing_sort_order`, `centerpiece_listing`, `landing_cards`), migration
  `0006`, `shop/views.py` (`landing`), `shop/console_views.py`
  (`collection_toggle_landing`), `shop/urls.py`,
  `shop/templates/shop/landing.html`, `_grid.html` (anchor id),
  `manage/collections.html`.
- **Verified:** 12 new tests (centerpiece selection, the live+featured+has-
  listings filter, ordering, the landing fallback, the anchor link, the
  toggle and its warning, auth); full suite green (123). Migrated and
  `collectstatic`'d the real database/static files.
- **Follow-ups:** right now there's one real collection ("Base Heros," not
  yet marked to show on landing) — toggle it on from the console's
  Collections page to see a real card live. Nothing else pending on this
  item.

---

## 2026-09-21 — First design review pass

*From the curator's live design review: renamed the site, separated the
enlarged tile's close control from the title, added a mobile swipe-to-dismiss
gesture, gave tiles/buttons a real hover shadow, and added a cursor shadow
effect. Two review items (the landing page's catalogue cards, and the
console's nav) need a decision before they're built, and the logo swap is
waiting on the file.*

- **Renamed the site** from "The T-Shirt Shop" to "The T-Shirt Brand" to
  match the domain, everywhere it's customer- or operator-facing: page
  titles, Open Graph tags, the header/footer wordmark, email sender name and
  CAN-SPAM postal line, the two-factor issuer name shown in authenticator
  apps, and the demo/seed content. Historical CHANGELOG entries and the
  external vision/build-plan documents are left as they were — they're a
  record of what was decided at the time, not live copy.
- **Separated the enlarged tile's close button from the title.** It was
  absolutely positioned over the info column with no reserved space, so it
  sat on top of the product name. It's now a distinct circular control with
  its own background, with the info column padded clear of it; unchanged on
  the stacked mobile layout, where it sits over the image instead.
- **Swipe down to dismiss, on mobile.** The enlarged tile now tracks a
  downward touch drag, following the finger 1:1, and either snaps back or
  slides fully off-screen (fading out) into the close action past a small
  threshold. A small handle bar at the top (mobile only) hints at the
  gesture. Scoped to the card itself, ignoring drags that start on the size
  dropdown, the buy buttons, or the thumbnail strip, so it doesn't fight
  those controls.
- **Real hover/press feedback.** Tiles now lift with a genuine drop shadow on
  hover (previously just a thin outline ring); buttons lift with a soft
  shadow on hover and settle back down on press. Kept subtle and consistent
  with the rest of the transition language (all of it already respects
  `prefers-reduced-motion`, which the base stylesheet turns into near-zero
  transition durations globally).
- **A soft cursor shadow, desktop only.** A blurred glow now follows the
  pointer with a slight trailing lag, reading as something hovering just
  above the page, and grows slightly over tiles and buttons. Only runs on
  devices reporting a real mouse (`hover: hover` and `pointer: fine`) and
  skips itself entirely under `prefers-reduced-motion: reduce`; the console
  doesn't get it, matching its own stated "lighter weight, less animation"
  design intent.
- **Dashboard: "Top designs" and "Where visits came from" are now their own
  cards**, matching the stat tiles above them, instead of two bare headings
  and lists sitting under the fold with no card treatment.
- **Files:** `shop/static/shop/css/style.css`, `shop/templates/shop/base.html`,
  `shop/templates/shop/_overlay.html`, `shop/templates/shop/manage/dashboard.html`,
  plus the rename across `config/settings.py`, `README.md`, `requirements.txt`,
  `shop/management/commands/seed_catalogue.py` / `seed_pages.py`, and every
  template title/meta tag.
- **Verified:** full test suite green (111, unchanged — this pass is
  template/CSS/JS, no behavior to newly cover); checked live afterwards
  against the real domain in both the desktop and a mobile viewport: the
  close button's separation, the mobile grab handle, the cursor shadow
  activating and growing over a tile (confirmed via its own DOM state, not
  just by eye), and the renamed title/meta tags.
- **A real gap this caught:** none of the CSS changes were actually visible
  live at first, because production (`DEBUG=False`) serves compiled,
  hashed static files from `staticfiles/`, and `collectstatic` hadn't been
  run since the edits — so the site was quietly still serving the old
  stylesheet. Running `python manage.py collectstatic` fixed it; **this is
  now a step to remember after every static-file (CSS/JS/image) change on
  this Windows/waitress setup**, the same way a Python change needs a
  restart.
- **Follow-ups / still open from the review:**
  - Logo swap — waiting on the file.
  - Landing page: show a few catalogue-type cards instead of individual
    shirts, linking through to the catalogue — needs a decision on what a
    "catalogue card" is before building it (see discussion).
  - Console nav: collapse the row of top-level tabs into a simpler, grouped
    structure — needs a decision on the grouping before building it (see
    discussion).
  - Dashboard cards are now correctly styled but not restyled beyond that;
    the deeper console visual pass is bundled with the nav item above.

---

## 2026-09-21 — Real data moved off the OneDrive-synced project folder

- **What:** `db.sqlite3`, `.env`, and `private_media/` (print-ready originals)
  now live at `D:\TCData\` — a plain local drive, not the OneDrive-synced
  `Desktop\TShirtBrand\` folder they'd been sitting in since the project
  started. `config/settings.py` reads `.env` from the OS environment variable
  `TCWEB_ENV_FILE` if it's set (`D:\TCData\.env` here), falling back to the
  project folder otherwise — so a plain checkout with no variable set still
  works for local dev, against its own separate, empty database, never the
  real one. `MEDIA_ROOT` (public product images) is now environment-driven
  too, the same way `PRIVATE_MEDIA_ROOT` already was, though it was left in
  the project folder for now since it holds nothing sensitive.
- **Why:** requested; the original reason for asking about this early on in
  this project's setup. Real customer and order data, and unreleased artwork,
  no longer sit in a folder that syncs to Microsoft's cloud.
- **Files:** `config/settings.py`, `.env.example`, `README.md`. Nothing on
  `D:\TCData\` is or was ever tracked by git.
- **Verified:** copied the live files (not left duplicated — confirmed the
  old copies were gone from the project folder after the move, sizes matched
  exactly on the new location); full test suite green (111) both before and
  after; confirmed live afterwards against the real domain: the shop, the
  console, and a design's signed Printful link all resolved correctly from
  the new location, and a clean shell with the environment variable unset
  correctly falls back to an empty local database rather than the real one.
- **Follow-ups:** OneDrive may still hold the old copies in its own online
  recycle bin / version history for a retention period even though they're
  gone locally; purging that, if wanted, is a OneDrive-side action on
  onedrive.com, outside what's changeable from this machine's filesystem.

---

## 2026-09-21 — Printful can now fetch private artwork; checkout is a safe placeholder

### Signed, expiring links for Printful

- **What:** `Design.print_file_url` now returns a real, working URL (was
  always `None`) — a signed, expiring link (`shop/printful_delivery.py`,
  `PRINTFUL_ARTWORK_LINK_MAX_AGE`, default 30 min) at
  `/printful/artwork/<id>/<token>/`, unauthenticated by design since Printful
  can't sign in. The token is bound to the design's id *and* its current
  file name, so it dies the instant the artwork is replaced or the design is
  deleted, on top of expiring. `sync_listing()` (send-to-Printful) and order
  fulfillment lines both use it automatically; the earlier guard that
  refused real Printful calls ("print file is private...") is now moot and
  removed, since there's a real link to hand over.
- **Why:** requested, to let the live Printful key be exercised for real
  instead of only against the mock.
- **Files:** `shop/printful_delivery.py` (new), `shop/models.py`
  (`Design.print_file_url`), `shop/printful.py` (`sync_listing`, guard
  removed), `shop/views.py` (`printful_artwork`), `shop/urls.py`,
  `config/settings.py`, `.env.example`.
- **Verified:** 15 new tests (expiry, tampering, wrong design, stale link
  after artwork replaced, deleted design, missing file, unauthenticated,
  console-host vs public-host) plus 5 updated Printful tests confirming
  `sync_listing`/fulfillment lines carry a working link; full suite green
  (111). Manually confirmed against the real Printful key: catalog reads
  succeed and authenticate correctly (no product was created — that's a
  real, visible action in the live Printful account and was left for the
  curator to trigger from the console when ready).
- **Follow-ups:** none blocking; a real "send to Printful" will now create a
  real product in the connected Printful store.

### Checkout is a safe placeholder until Stripe is set up

- **What:** with no Stripe keys configured (Stripe account creation hit a
  snag), the cart page shows a disabled "Checkout" button with a short note
  instead of a live one, and the checkout endpoint itself refuses before
  creating anything — no `Order` row, no charge, nothing queued — showing an
  on-brand message instead. Previously, every checkout attempt (even now, in
  production with no Stripe key) silently created an abandoned
  `pending_payment` Order row that would never resolve; that's fixed too.
  Local dev is unaffected: with `DEBUG=True` the existing simulated checkout
  still works for testing the full order pipeline without Stripe.
- **Why:** requested, so the storefront reads as intentional rather than
  broken while Stripe is pending, without risking a real (or fake) order
  being taken.
- **Files:** `shop/views.py` (`checkout_open`, `checkout`),
  `shop/context_processors.py`, `shop/templates/shop/_cart_body.html`,
  `_cart_drawer_body.html`.
- **Verified:** 8 new tests (no order created in production without Stripe,
  no orphan rows across repeated attempts, cart keeps its contents, empty
  cart's own message still wins, dev simulated checkout still works, correct
  button shown with/without Stripe keys); full suite green (111).
- **Follow-ups:** none; remove once real Stripe keys are in place (the
  button reappears automatically).

---

## 2026-09-21 — Run waitress as a module, not the .exe shim

- **What:** README's run command changed from `waitress-serve ...` to
  `python -m waitress ...`.
- **Why:** on this Windows machine, Windows Smart App Control blocks
  `waitress-serve.exe` (an unsigned, auto-generated launcher) as unrecognized
  software, which silently kept the site's app server from (re)starting.
  `python.exe` itself isn't affected, so running waitress as a module sidesteps
  it entirely with no behavior change. No code change; documentation only.
- **Verified:** restarted the live server with the new command; site, console
  and media all reachable through Cloudflare afterwards.
- **Follow-ups:** Windows-only quirk; moot once Milestone 6 moves the app to a
  Linux VPS under gunicorn.

---

## 2026-09-19 — Storefront images now load (public media served)

- **What:** the public media folder (mockups, lifestyle shots, collection art) is now
  served on both hosts at `/media/...`, in production as well as debug. Only plain
  raster images are served (`png jpg jpeg webp gif avif`); SVG, HTML and anything
  else return 404, and path traversal is refused. Responses carry `nosniff` and a
  one-day public cache header. Print-ready originals are unaffected: they live in
  private storage and are still reachable only in the console.
- **Why:** a live listing showed a broken image. Its mockup was requested from
  `/media/listings/...` and returned 404, because uploaded files were only served
  with `DEBUG=True`.
- **Files:** `shop/public_media.py` (new), `config/urls.py`, `config/urls_console.py`.
- **Verified:** 7 new tests (served with safe headers, non-images refused, originals
  and traversal unreachable, both hosts, a live listing's page and image load);
  full suite green (89).
- **Follow-ups:** images are served from this machine; Cloudflare will cache them, but
  Cloudflare R2 remains the launch plan. Duplicate design 1 (no listings) is still
  in the database, and the "Basic T" tee prices at $53, over the $40 tee ceiling.

---

## 2026-09-19 — Print-ready originals are private (console-only)

- **What:** Design originals (SVG or PNG) are now stored in `private_media/`
  (`PRIVATE_MEDIA_ROOT`), outside public media, with no public URL. They are shown
  only through a staff-only view on the console host (`/designs/<id>/artwork/`),
  behind sign-in and two-factor, with a locked-down policy so an SVG is displayed
  as an image and can never run script. SVG uploads are now accepted (scripts and
  entity tricks rejected). Removed the raw admin's artwork upload. The existing
  original was moved into private storage and the two duplicate files were deleted.
- **Why:** the original is the print-ready file and shouldn't be downloadable;
  product images were also returning 404 on the live site.
- **Files:** `shop/storage.py` (new), `shop/models.py` + migration `0005`,
  `shop/console_views.py`, `shop/urls.py`, `shop/printful.py`, `shop/fulfillment.py`,
  `shop/admin.py`, `config/settings.py`, `.gitignore`, `.env.example`.
- **Verified:** 17 new tests (private storage, headers, auth + 2FA, console-host only,
  unsafe SVGs); full suite green (82). Real DB backed up before the migration.
- **Follow-ups:** sending a design to Printful is now refused with a clear message
  (Printful can't reach a private file); it needs a signed, expiring link. Storefront
  images (downsized PNG/WebP copies and mockups) are still not served publicly.

---

## 2026-09-19 — Upload fixes and the product-template dashboard

*One commit: "Fix duplicate-name uploads; add a product-template dashboard" (see `git log` for the hash).*

### Uploading the same artwork twice no longer crashes

- **What:** Dropping a file whose name matches an existing design used to return the
  "Something went wrong" page. Design slugs are now made unique (`pillars`,
  `pillars-2`, ...); product-template slugs get the same protection. Each uploaded
  file is now all-or-nothing: a failure keeps nothing for that file (no half-made
  design, no stray file left on disk) and the other files in the batch still go
  through. Files that aren't readable images (including SVG, for now) are skipped
  with a clear message instead of an error page. Duplicate titles are allowed and
  flagged with a note.
- **Why:** Diagnosed from the server log: `UNIQUE constraint failed: shop_design.slug`
  on `/listings/intake/`. `Design.save()` slugified the title without checking it was
  free, and the file was written to disk before the database insert failed, leaving
  orphan copies in `media/designs/`.
- **Files:** `shop/models.py` (`unique_slug`, `Design.save`, `ProductTemplate.save`),
  `shop/console_views.py` (`listings_intake`).
- **Verified:** automated tests for repeat uploads, batches, non-images, a mid-batch
  failure (rollback and no orphan file), and slug edge cases; full suite green.
- **Follow-ups:** two orphan copies from the earlier failed uploads still sit in
  `media/designs/` (`..._XorIFu8.png`, `..._gSULDqD.png`) and were left untouched
  pending sign-off to delete.

### Product templates: a console page, and uploads that explain themselves

- **What:** New **Templates** page in the console (`/templates/` on the console host,
  `/manage/templates/` locally) to create, edit and delete product templates: name,
  product type, base cost, absorbed shipping, default sizes (one per line as
  `label, width, height`) and the optional Printful mapping. Shows each template's
  landed cost, the suggested price from the pricing rule `(base + ship) x 2.5`,
  how many listings use it, and warnings (zero costs, tee over the $40 ceiling, no
  sizes). Editing a template affects new uploads only. A template in use by listings
  can't be deleted. The Listings page now says when no templates exist, and an
  upload with no templates is refused with a pointer to the Templates page instead
  of silently creating a design with no listings.
- **Why:** Uploads build a tee and sticker listing from templates, and none existed
  because they were only created by the demo-data command. The first upload therefore
  produced a design with 0 listings and no explanation.
- **Files:** `shop/console_views.py` (`product_templates`, `product_template_edit`,
  `product_template_delete`, `parse_sizes`), `shop/urls.py`,
  `shop/templates/shop/manage/templates.html`, `template_edit.html`, `base.html`
  (nav link), `listings.html` (notice), `shop/models.py` (`ProductTemplate.landed_cost`,
  `suggested_price`).
- **Verified:** automated tests for create/edit/delete, validation messages,
  duplicate names, size parsing, the in-use guard, auth, and that existing listings
  are unaffected by template edits.
- **Follow-ups:** the actual tee and sticker costs and sizes are yours to enter on the
  new page; nothing was invented. One design (id 1) already exists with no listings
  from the earlier upload.
- **Not done yet (next):** serving images. Uploaded files still return 404 on the live
  site (media is only served with `DEBUG=True`), and the print-ready original is
  stored in the same folder. Plan: keep originals private and serve them only on the
  console host, and publish downsized PNG/WebP copies for the storefront.

---

## Earlier history (from git, most recent first)

| Date | Commit | Change |
| --- | --- | --- |
| 2026-09-19 | `98e6827` | README brought up to date; `waitress` added for Windows. |
| 2026-09-19 | `1e1fe55` | Console served at the root of a private `CONSOLE_HOST` (`manage.` host); other hosts stop serving `/manage/` and `/admin/`. |
| 2026-09-19 | `1c00ac2` | Two-factor (authenticator app / backup codes) required for the console and admin; enroll with `manage.py otp_setup`. |
| 2026-09-18 | `b53ce1b` | Trust Cloudflare Tunnel's `X-Forwarded-Proto` so Django sees HTTPS. |
| 2026-09-18 | `abbe5c2` | Ignore the `get-pip.py` installer download. |
| 2026-09-18 | `b26f6bc` | `ALLOWED_HOSTS` defaults to `localhost,127.0.0.1` when unset. |
| 2026-09-18 | `f0b4072` | Fix the broken `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` parsing (syntax error). |
| 2026-09-13 | `d75f24c` | Identity: real crest wired in, palette retuned to match. |
| 2026-09-06 | `4ae2bc4` | Review pass: five storefront adjustments. |
| 2026-09-05 | `168bc41` | Milestone 5: content, legal and the front door. |
| 2026-09-05 | `da822d7` | Milestone 4: the curator's console. |
| 2026-09-05 | `f2120c8` | Milestone 3: Printful integration and the order pipeline. |

Milestones 0-2 (foundations, catalogue, cart and checkout) predate this log; see
`git log` and the build plan.
