"""The curator's console: listings (intake, editor, prints, images, sending to the supplier)."""

import logging
import mimetypes
import xml.etree.ElementTree as ET
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import Max
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from shop import listing_sync
from shop.models import (
    Collection,
    Design,
    Listing,
    ListingImage,
    ListingPrint,
    ListingSize,
    PrintPlacement,
    PrintPosition,
    ProductTemplate,
    ProductType,
    Status,
    Tag,
)
from shop.orders import OrderItem
from shop.storage import get_private_storage
from tshirtbrand.bootstrap import get_image_tool, get_supplier
from tshirtbrand.core.catalogue.api import Version, next_version, product_name
from tshirtbrand.core.fulfilment.api import MOCKUP_FAILED, MOCKUP_WORKING, SupplierError

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------ listings

SHORT_STATUS = [(Status.DRAFT, "Draft"), (Status.HIDDEN, "Hidden"), (Status.LIVE, "Live")]

@staff_member_required
def listings(request):
    status = request.GET.get("status", "")
    qs = Listing.objects.select_related("design", "collection", "template").prefetch_related(
        "images", "prints__design")
    if status in Status.values:
        qs = qs.filter(status=status)
    groups = {
        "Draft": qs.filter(status=Status.DRAFT),
        "Hidden": qs.filter(status=Status.HIDDEN),
        "Live": qs.filter(status=Status.LIVE),
    } if not status else {dict(Status.choices)[status]: qs}
    return render(request, "shop/manage/listings.html", {
        "groups": [(k, list(v)) for k, v in groups.items()],
        "status": status,
        "status_choices": Status.choices,
        "has_templates": ProductTemplate.objects.exists(),
        "has_listings": Listing.objects.exists(),
        "counts": {label: Listing.objects.filter(status=value).count() for value, label in SHORT_STATUS},
        "make_templates": _make_templates(),
        "default_template_id": getattr(ProductTemplate.objects.filter(product_type=ProductType.TEE).first(), "pk", None),
        "status_options": SHORT_STATUS,
        "has_sticker_template": ProductTemplate.objects.filter(product_type=ProductType.STICKER).exists(),
    })


def _make_templates():
    """The templates a new listing can be made from: everything but stickers (a sticker is made alongside)."""
    return list(ProductTemplate.objects.exclude(product_type=ProductType.STICKER).order_by("product_type", "name"))


def _is_image(f):
    """True if Pillow can open the upload as a raster image."""
    try:
        return get_image_tool().is_raster(f.read())
    finally:
        f.seek(0)


SVG_MAX_BYTES = 20 * 1024 * 1024


def _is_svg(f):
    """True for a well-formed, script-free SVG document.

    SVGs are private and only shown in the console inside a sandbox, but they
    should still be plain artwork: no scripts, no entity tricks.
    """
    try:
        if f.size > SVG_MAX_BYTES:
            return False
        raw = f.read()
        lowered = raw.lower()
        if b"<!entity" in lowered or b"<script" in lowered or b"javascript:" in lowered:
            return False
        root = ET.fromstring(raw)
        return root.tag.rsplit("}", 1)[-1].lower() == "svg"
    except Exception:  # noqa: BLE001 - anything unparseable is "not an SVG"
        return False
    finally:
        f.seek(0)


def _is_artwork(f):
    return _is_svg(f) if f.name.lower().endswith(".svg") else _is_image(f)


def _title_from_filename(name):
    stem = name.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").strip().title()
    return stem[:120] or "Untitled"


def _new_listing(design, tpl, *, placement=""):
    """A draft listing of `design` from template `tpl`, priced at the suggested price, with the template's sizes."""
    listing = Listing.objects.create(
        design=design, template=tpl, product_type=tpl.product_type, status=Status.DRAFT,
        base_cost=tpl.base_cost, shipping_est=tpl.shipping_est, print_placement=placement,
    )
    listing.price = listing.suggested_price
    listing.save(update_fields=["price"])
    for i, size in enumerate(tpl.default_sizes or []):
        ListingSize.objects.create(
            listing=listing, label=size["label"],
            width_in=size.get("width_in"), height_in=size.get("height_in"), sort_order=i,
        )
    return listing


@staff_member_required
@require_POST
def listings_intake(request):
    """Quick-create. Drop one or more FRONT designs, and optionally a BACK design, and get draft listings.

    - front files only: one design per file, titled from the file name (or the Title field when there is one file);
    - front + back (one front file): one design and a shirt listing with the back design as its back print;
    - back only: a shirt listing whose main print is on the back.
    A sticker listing is made beside each shirt listing unless turned off (a sticker has no back).

    Each design is all-or-nothing: if anything fails, nothing is kept for it (no half-made design, no stray file on
    disk) and the rest carry on.
    """
    fronts = [f for f in request.FILES.getlist("front") + request.FILES.getlist("artwork") if f]
    back = request.FILES.get("back")
    if not fronts and not back:
        messages.error(request, "No files received. Drop a front design, a back design, or both.")
        return redirect("shop:manage_listings")
    if len(fronts) > 1 and back:
        messages.error(request, "A back design goes with one front design. Drop several fronts without a back, "
                                "or one front with its back. Nothing was uploaded.")
        return redirect("shop:manage_listings")

    chosen = (request.POST.get("template") or "").strip()
    if chosen:
        main_tpl = ProductTemplate.objects.exclude(product_type=ProductType.STICKER).filter(
            pk=chosen if chosen.isdigit() else 0).first()
        if main_tpl is None:
            messages.error(request, "That isn't a template a listing can be made from. Nothing was uploaded.")
            return redirect("shop:manage_listings")
    else:
        main_tpl = ProductTemplate.objects.filter(product_type=ProductType.TEE).first()
    sticker_tpl = (ProductTemplate.objects.filter(product_type=ProductType.STICKER).first()
                   if request.POST.get("sticker", "1") != "0" else None)
    if main_tpl is None and sticker_tpl is None:
        messages.error(
            request,
            "Set up a product template first. Uploads create a listing from each template "
            "(garment, costs, sizes), and there are none yet. Nothing was uploaded.",
        )
        return redirect(reverse("shop:manage_catalogue_setup") + "#templates")

    typed_title = (request.POST.get("title") or "").strip()[:120]
    jobs = []   # (front or None, back or None)
    for f in fronts:
        jobs.append((f, back if len(fronts) == 1 else None))
    if not fronts:
        jobs.append((None, back))

    made, duplicates, not_images, failed, used = 0, 0, [], [], []
    for front, back_file in jobs:
        lead = front or back_file
        if not _is_artwork(lead) or (front and back_file and not _is_artwork(back_file)):
            not_images.extend(f.name for f in (front, back_file) if f is not None and not _is_artwork(f))
            continue
        title = typed_title if (typed_title and len(jobs) == 1) else _title_from_filename(lead.name)
        duplicate = Design.objects.filter(title=title).exists()
        saved = []
        try:
            with transaction.atomic():
                design = Design.objects.create(title=title, story="")
                design.artwork.save(lead.name, lead, save=True)
                saved.append(design.artwork.name)
                back_only = front is None
                if main_tpl is not None:
                    if back_only:
                        _new_listing(design, main_tpl, placement=PrintPlacement.BACK)
                    elif back_file is not None:
                        listing = _new_listing(design, main_tpl, placement=PrintPlacement.FRONT)
                        back_design = Design.objects.create(title=f"{title} \u2014 back"[:120])
                        back_design.artwork.save(back_file.name, back_file, save=True)
                        saved.append(back_design.artwork.name)
                        ListingPrint.objects.create(listing=listing, placement=PrintPlacement.BACK, design=back_design,
                                                    sort_order=0)
                    else:
                        _new_listing(design, main_tpl)
                if sticker_tpl is not None and not back_only:
                    _new_listing(design, sticker_tpl)
        except Exception:  # noqa: BLE001 - report it, keep going with the other files
            logger.exception("Design intake failed for %r", lead.name)
            failed.append(lead.name)
            for name in saved:   # the database rolled back; don't leave the files behind
                get_private_storage().delete(name)
            continue
        made += 1
        duplicates += duplicate
        used.append(title)

    if made:
        messages.success(request, f"Created {made} draft design(s). Not connected to Printful yet.")
    if duplicates:
        messages.info(
            request,
            f"{duplicates} of them share a title with an existing design and were added as separate "
            "designs. Rename them in the editor if you want them told apart.",
        )
    if not_images:
        messages.error(
            request,
            "Skipped (not a readable PNG, JPEG, WebP or SVG file): " + ", ".join(not_images) + ".",
        )
    if failed:
        messages.error(
            request,
            "Couldn't add: " + ", ".join(failed) + ". Nothing was saved for those; the error is in the server log.",
        )
    templates = [t for t in (main_tpl, sticker_tpl) if t is not None]
    if made and any(t.landed_cost == 0 for t in templates):
        messages.warning(
            request,
            "A template has $0 costs, so its new listings are priced at $0. Set the costs on the Templates page.",
        )
    return redirect("shop:manage_listings")


@staff_member_required
def design_artwork(request, pk):
    """Show a design's private print-ready original. Console host only, staff + 2FA.

    Served with a locked-down policy so an SVG is displayed as an image and can
    never run script or load anything, even if opened directly.
    """
    design = get_object_or_404(Design, pk=pk)
    if not design.artwork:
        raise Http404("No artwork for this design.")
    try:
        handle = design.artwork.open("rb")
    except FileNotFoundError:
        raise Http404("The artwork file is missing.")
    content_type = mimetypes.guess_type(design.artwork.name)[0] or "application/octet-stream"
    response = FileResponse(handle, content_type=content_type)
    response["Content-Security-Policy"] = "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    response["X-Robots-Tag"] = "noindex"
    return response


def _switch_template(listing, raw_id):
    """Point the listing at another product template of the same kind (e.g. a different
    shirt). Returns (switched, error). Local only: nothing is sent to Printful. The old
    product keeps taking orders on its own ids until the listing is re-sent; the catalog
    ids belong to the old shirt, so they are cleared for Match sizes to refill."""
    raw_id = (raw_id or "").strip()
    if not raw_id or raw_id == str(listing.template_id):
        return False, None
    new = ProductTemplate.objects.filter(pk=raw_id).first() if raw_id.isdigit() else None
    if new is None or new.product_type != listing.product_type:
        return False, "That isn't a template this listing can switch to. Everything else was saved."
    effective = listing.print_placement or new.print_placement or PrintPlacement.FRONT
    clash = listing.prints.filter(placement=effective).first()
    if clash:
        return False, (f"{new.name} prints on the {PrintPlacement(effective).label.lower()} by default, where this "
                       "listing already has an additional print. Set the main print's placement or remove that print first. "
                       "Everything else was saved.")
    listing.template = new
    listing.sizes.update(printful_catalog_variant_id="")
    return True, None


@staff_member_required
def listing_edit(request, pk):
    listing = get_object_or_404(
        Listing.objects.select_related("design", "template", "collection").prefetch_related(
            "sizes", "images", "design__tags", "prints__design"
        ),
        pk=pk,
    )
    if request.method == "POST":
        d = listing.design
        d.title = request.POST.get("title", d.title).strip() or d.title
        d.story = request.POST.get("story", "")
        if request.POST.get("origin") in Design.Origin.values:
            d.origin = request.POST["origin"]
        checked = request.POST.get("ip_checked_on", "").strip()
        if "ip_checked_on" in request.POST:
            try:
                d.ip_checked_on = date.fromisoformat(checked) if checked else None
            except ValueError:
                messages.error(request, "That date isn't valid (use YYYY-MM-DD); the rights date was left as it was.")
        if "ip_notes" in request.POST:
            d.ip_notes = request.POST["ip_notes"].strip()
        d.save()
        d.tags.set(_tags_from_csv(request.POST.get("tags", "")))

        switched, switch_error = _switch_template(listing, request.POST.get("template", ""))
        if switch_error:
            messages.error(request, switch_error)
        listing.color = request.POST.get("color", "")
        price = request.POST.get("price", "").strip()
        if price:
            listing.price = Decimal(price)
        if switched:
            # a different shirt costs differently: take the new template's estimates over the form's old figures
            listing.base_cost = listing.template.base_cost
            listing.shipping_est = listing.template.shipping_est
        else:
            listing.base_cost = Decimal(request.POST.get("base_cost", listing.base_cost) or 0)
            listing.shipping_est = Decimal(request.POST.get("shipping_est", listing.shipping_est) or 0)
        comp = request.POST.get("competitor_price", "").strip()
        listing.competitor_price = Decimal(comp) if comp else None
        cid = request.POST.get("collection", "")
        listing.collection = Collection.objects.filter(pk=cid).first() if cid else None
        try:
            listing.print_scale_pct = max(25, min(100, int(request.POST.get("print_scale_pct") or 100)))
        except ValueError:
            listing.print_scale_pct = 100
        if request.POST.get("print_position") in PrintPosition.values:
            listing.print_position = request.POST["print_position"]
        # front/back (or blank = the template's default); unknown values are ignored
        if request.POST.get("print_placement", None) in ("", *(PrintPlacement.FRONT, PrintPlacement.BACK)):
            new_placement = request.POST["print_placement"]
            effective = new_placement or listing.template.print_placement or PrintPlacement.FRONT
            clash = listing.prints.filter(placement=effective).first()
            if clash:
                messages.error(
                    request,
                    f"The {clash.get_placement_display().lower()} already has an additional print, so the main "
                    "print can't move there. Remove that additional print first. Everything else was saved.")
            else:
                listing.print_placement = new_placement
        listing.save()

        for size in listing.sizes.all():
            v = request.POST.get(f"size_price_{size.id}", "").strip()
            size.price_override = Decimal(v) if v else None
            size.save(update_fields=["price_override"])

        if switched:
            messages.success(
                request,
                f"Changed the shirt to {listing.template.name}. Base cost and shipping were set to that template's "
                f"estimates (${listing.base_cost} + ${listing.shipping_est}); the retail price was left alone. "
                "Pick its color and save, then use the Printful button at the top (it matches the sizes itself). "
                "Nothing has changed on Printful yet.")
        else:
            messages.success(request, "Saved.")
        return redirect("shop:manage_listing_edit", pk=pk)

    color_options = []
    blueprint_id = listing.template.printful_blueprint_id
    if blueprint_id:
        try:
            color_options = listing_sync.catalog_color_options(blueprint_id)
        except SupplierError:
            pass  # fall back to the free-text color field below; never break the page over this
    current_color = next((o for o in color_options if o["name"] == listing.color), None)

    connected = listing.is_connected
    version = Version(listing.version_whole, listing.version_front, listing.version_back)
    legacy = connected and not (listing.printful_sent_front or listing.printful_sent_back)
    changes = listing.changes_since_sent()
    return render(request, "shop/manage/listing_edit.html", {
        "listing": listing,
        "status_options": SHORT_STATUS,
        "printful_changes": listing.printful_changes_not_sent,
        # what the product is called on Printful now (a product sent before versions were recorded has no number)
        "printful_current_name": (listing.design.title if legacy else product_name(listing.design.title, version)) if connected else "",
        "printful_next_name": product_name(listing.design.title, next_version(version, changes)) if connected else "",
        "waiting": 1 if (connected and request.GET.get("preview") == "wait" and not listing.preview_images) else 0,
        "template_choices": ProductTemplate.objects.filter(product_type=listing.product_type),
        "has_orders": OrderItem.objects.filter(listing=listing).exists(),
        "collections": Collection.objects.all(),
        "all_tags": Tag.objects.all(),
        "image_kinds": ListingImage.Kind.choices,
        "is_mock": get_supplier().simulated,
        "color_options": color_options,
        "current_color": current_color,
        "printful_product_url": get_supplier().dashboard_url(
            listing.template.printful_blueprint_name, listing.product_type) if color_options else "",
        "not_us_produced": blueprint_id and get_supplier().made_in_us(blueprint_id) is False,
        "unmatched_sizes": listing_sync.missing_catalog_sizes(listing) if listing.is_connected else [],
        # sent to Printful but a size has no id there yet: an order for it would fail at fulfilment
        "sizes_without_ids": [s.label for s in listing.sizes.all() if not s.printful_variant_id] if listing.is_connected else [],
        "prints": list(listing.prints.all()),
        "free_placements": [
            (v, l) for v, l in ((PrintPlacement.FRONT.value, "Front"), (PrintPlacement.BACK.value, "Back"))
            if v != listing.effective_print_placement and not any(p.placement == v for p in listing.prints.all())
        ],
        "artwork_designs": Design.objects.exclude(artwork="").exclude(artwork__isnull=True).order_by("title"),
        "print_positions": PrintPosition.choices,
        "design_origins": Design.Origin.choices,
        "placement_choices": [(PrintPlacement.FRONT.value, "Front"), (PrintPlacement.BACK.value, "Back")],
    })


def _tags_from_csv(csv):
    out = []
    for name in [t.strip() for t in csv.split(",") if t.strip()]:
        out.append(Tag.objects.get_or_create(slug=slugify(name), defaults={"name": name})[0])
    return out


def _warn_if_sizes_lack_ids(request, listing):
    """After a send, every size should hold Printful's id for it; orders can't be
    built without it. Say so loudly rather than let the first order find out."""
    blank = list(listing.sizes.filter(printful_variant_id="").values_list("label", flat=True))
    if blank:
        messages.warning(
            request,
            f"Sent, but Printful's size ids weren't read back for: {', '.join(blank)}. Before taking orders for this "
            "listing, press \u201cRebuild on Printful\u201d on this page. That makes another new product, so delete "
            "this one in Printful afterwards.")


@staff_member_required
@require_POST
def listing_send_to_printful(request, pk):
    listing = get_object_or_404(Listing, pk=pk)
    try:
        listing_sync.sync_listing(listing)
        messages.success(request, f"{listing.design.title} sent to Printful.")
        _warn_if_sizes_lack_ids(request, listing)
    except SupplierError as exc:
        messages.error(request, str(exc))
    return redirect("shop:manage_listing_edit", pk=pk)


def _scale_from(raw):
    try:
        return max(25, min(100, int(raw or 100)))
    except (TypeError, ValueError):
        return 100


def _drop_orphan_design(design):
    """Delete a design (and its private file) that nothing uses any more -- the
    artwork uploaded just for an additional print, once that print is removed."""
    if design is None:
        return
    if design.listings.exists() or design.used_as_extra_print.exists():
        return
    name = design.artwork.name if design.artwork else None
    design.delete()
    if name:
        get_private_storage().delete(name)


@staff_member_required
@require_POST
def listing_delete(request, pk):
    """Delete a listing, and its design too when nothing else uses it. Refused for a live
    listing (unpublish first) and for one that has been ordered (the order history and
    reprints need it: hide it instead). Never touches Printful: the product stays in the store."""
    listing = get_object_or_404(Listing.objects.select_related("design"), pk=pk)
    stay = redirect("shop:manage_listing_edit", pk=pk)
    title = listing.design.title
    if listing.status == Status.LIVE:
        messages.error(request, f"“{title}” is live. Unpublish it first, then delete it.")
        return stay
    if OrderItem.objects.filter(listing=listing).exists():
        messages.error(
            request,
            f"“{title}” has been ordered, and the order history and reprints depend on it, so it can't be "
            "deleted. Set it to hidden to take it off the shop.")
        return stay

    design, printful_id = listing.design, listing.printful_product_id
    extra_designs = [p.design for p in listing.prints.select_related("design") if p.design_id]
    with transaction.atomic():
        listing.delete()
    for d in extra_designs:
        _drop_orphan_design(d)
    design_gone = not design.listings.exists() and not design.used_as_extra_print.exists()
    _drop_orphan_design(design)

    note = (f" It is still on Printful (product {printful_id}); delete it there by hand." if printful_id else "")
    if design_gone:
        messages.success(request, f"Deleted “{title}” and its artwork.{note}")
    else:
        messages.success(request, f"Deleted this listing of “{title}”. The design stays, because it has other listings.{note}")
    return redirect("shop:manage_listings")


@staff_member_required
@require_POST
def listing_print_add(request, pk):
    """Add another print area (e.g. a small front design) to a listing."""
    listing = get_object_or_404(Listing.objects.select_related("design", "template"), pk=pk)
    back = redirect(reverse("shop:manage_listing_edit", args=[pk]) + "#print-areas")

    placement = request.POST.get("placement", "")
    if placement not in (PrintPlacement.FRONT, PrintPlacement.BACK):
        messages.error(request, "Choose front or back for the additional print.")
        return back
    label = PrintPlacement(placement).label
    if placement == listing.effective_print_placement:
        messages.error(request, f"The main print is already on the {label.lower()}. Move it first, or pick the other side.")
        return back
    if listing.prints.filter(placement=placement).exists():
        messages.error(request, f"There is already an additional print on the {label.lower()}.")
        return back

    scale = _scale_from(request.POST.get("scale_pct"))
    position = request.POST.get("position")
    if position not in PrintPosition.values:
        position = PrintPosition.CENTER

    upload = request.FILES.get("artwork")
    design = None
    saved_name = None
    try:
        with transaction.atomic():
            if upload:
                if not _is_artwork(upload):
                    messages.error(request, "That file isn't a readable PNG, JPEG, WebP or SVG image.")
                    return back
                design = Design.objects.create(title=f"{listing.design.title} \u2014 {label.lower()}"[:120])
                design.artwork.save(upload.name, upload, save=True)
                saved_name = design.artwork.name
            elif request.POST.get("design"):
                design = (Design.objects.exclude(artwork="").exclude(artwork__isnull=True)
                          .filter(pk=request.POST["design"]).first()) if request.POST["design"].isdigit() else None
                if design is None:
                    messages.error(request, "That design has no artwork to print.")
                    return back
            ListingPrint.objects.create(
                listing=listing, placement=placement, design=design, scale_pct=scale, position=position,
                sort_order=listing.prints.count(),
            )
    except Exception:  # noqa: BLE001 - nothing half-made, file removed
        logger.exception("Adding a print area to listing %s failed", pk)
        if saved_name:
            get_private_storage().delete(saved_name)
        messages.error(request, "Couldn't add that print area. Nothing was saved; the error is in the server log.")
        return back

    messages.success(request, f"Added a {label.lower()} print. Update the base cost if Printful charges for it.")
    return back


def _replace_design_artwork(design, upload):
    """Swap a design's artwork file for `upload`, in place. The old file is removed and the
    version bumped, so a listing sent to Printful with the old file shows as needing a re-send."""
    storage = get_private_storage()
    old = design.artwork.name if design.artwork else None
    design.artwork.save(upload.name, upload, save=False)
    design.artwork_version += 1
    design.save()
    if old and old != design.artwork.name:
        storage.delete(old)


@staff_member_required
@require_POST
def listing_replace_artwork(request, pk):
    """Replace the main design's artwork file."""
    listing = get_object_or_404(Listing.objects.select_related("design"), pk=pk)
    back = redirect(reverse("shop:manage_listing_edit", args=[pk]) + "#artwork")
    upload = request.FILES.get("artwork")
    if not upload:
        messages.error(request, "Choose an image file to replace the artwork with.")
        return back
    if not _is_artwork(upload):
        messages.error(request, "That file isn't a readable PNG, JPEG, WebP or SVG image. The artwork was left as it was.")
        return back
    design = listing.design
    _replace_design_artwork(design, upload)
    others = design.listings.exclude(pk=pk).count()
    messages.success(
        request,
        "Artwork replaced."
        + (f" This design is shared with {others} other listing{'s' if others != 1 else ''}, which now use the new file too." if others else "")
        + (" Printful still has the old file: press “Update Printful” to send the new one." if listing.is_connected else ""))
    return back


@staff_member_required
@require_POST
def listing_print_replace_artwork(request, pk, print_pk):
    """Replace the artwork of an additional print. It gets a design of its own, so the main
    print (and any other listing sharing the old artwork) is untouched."""
    p = get_object_or_404(ListingPrint.objects.select_related("listing__design", "design"), pk=print_pk, listing_id=pk)
    back = redirect(reverse("shop:manage_listing_edit", args=[pk]) + "#print-areas")
    upload = request.FILES.get("artwork")
    if not upload:
        messages.error(request, "Choose an image file to replace the artwork with.")
        return back
    if not _is_artwork(upload):
        messages.error(request, "That file isn't a readable PNG, JPEG, WebP or SVG image. The print was left as it was.")
        return back
    label = p.get_placement_display()
    old_design = p.design
    design = Design.objects.create(title=f"{p.listing.design.title} — {label.lower()}"[:120])
    try:
        design.artwork.save(upload.name, upload, save=True)
    except Exception:  # noqa: BLE001 - leave nothing half-made
        logger.exception("Replacing the artwork of print %s failed", print_pk)
        design.delete()
        messages.error(request, "Couldn't save that file. The print was left as it was; the error is in the server log.")
        return back
    p.design = design
    p.save(update_fields=["design"])
    _drop_orphan_design(old_design)
    messages.success(
        request,
        f"{label} print artwork replaced."
        + (" Printful still has the old file: press “Update Printful” to send the new one." if p.listing.is_connected else ""))
    return back


@staff_member_required
@require_POST
def listing_print_update(request, pk, print_pk):
    p = get_object_or_404(ListingPrint, pk=print_pk, listing_id=pk)
    p.scale_pct = _scale_from(request.POST.get("scale_pct"))
    if request.POST.get("position") in PrintPosition.values:
        p.position = request.POST["position"]
    p.save(update_fields=["scale_pct", "position"])
    messages.success(request, f"{p.get_placement_display()} print updated.")
    return redirect(reverse("shop:manage_listing_edit", args=[pk]) + "#print-areas")


@staff_member_required
@require_POST
def listing_print_delete(request, pk, print_pk):
    p = get_object_or_404(ListingPrint, pk=print_pk, listing_id=pk)
    design, label = p.design, p.get_placement_display()
    p.delete()
    _drop_orphan_design(design)
    messages.success(request, f"{label} print removed.")
    return redirect(reverse("shop:manage_listing_edit", args=[pk]) + "#print-areas")


@staff_member_required
@require_POST
def listing_resend_to_printful(request, pk):
    """Build a fresh Printful product from the listing as it is now (new shirt,
    color, placement...) and point the listing at it. A real Printful write,
    made only on this click. The old product is left in the store, untouched."""
    listing = get_object_or_404(Listing.objects.select_related("template", "design"), pk=pk)
    if not listing.is_connected:
        messages.error(request, "This listing isn't on Printful yet \u2014 use Send to Printful.")
        return redirect("shop:manage_listing_edit", pk=pk)
    if not get_supplier().simulated:
        missing = listing_sync.missing_catalog_sizes(listing)
        if missing:
            messages.error(
                request,
                f"Match sizes to Printful variants first \u2014 no match yet for: {', '.join(missing)}.")
            return redirect("shop:manage_listing_edit", pk=pk)
    old = listing.printful_product_id
    try:
        listing_sync.sync_listing(listing, replace=True)
    except SupplierError as exc:
        messages.error(request, f"Printful wouldn't create the new product: {exc}")
        return redirect("shop:manage_listing_edit", pk=pk)
    messages.success(
        request,
        f"Sent to Printful as a new product ({listing.printful_product_id}). The old product ({old}) is "
        "still in your Printful store \u2014 delete it there once you've checked the new one.")
    _warn_if_sizes_lack_ids(request, listing)
    return redirect("shop:manage_listing_edit", pk=pk)


@staff_member_required
@require_POST
def listing_refresh_preview(request, pk):
    """Re-read this listing's Printful product and keep Printful's render of it, so the
    placement, size and colour can be checked before listing. A real, read-only call
    made only on this click."""
    listing = get_object_or_404(Listing, pk=pk)
    back = redirect(reverse("shop:manage_listing_edit", args=[pk]) + "#printful-preview")
    try:
        found = listing_sync.refresh_preview(listing)
    except SupplierError as exc:
        messages.error(request, str(exc))
        return back
    if found:
        messages.success(request, f"Printful's preview updated ({found} image{'s' if found != 1 else ''}).")
    else:
        messages.info(request, "Printful hasn't produced a preview yet. It draws it a minute or so after a "
                               "product is sent, so try again shortly.")
    return back


@staff_member_required
@require_POST
def listing_refresh_printful_sizes(request, pk):
    """Re-read this listing's Printful product and store each size's real sync
    variant id. A real, read-only Printful call, made only on this click."""
    listing = get_object_or_404(Listing.objects.select_related("template"), pk=pk)
    try:
        matched, unmatched = listing_sync.refresh_sync_variants(listing)
    except SupplierError as exc:
        messages.error(request, str(exc))
        return redirect("shop:manage_listing_edit", pk=pk)

    if matched and not unmatched:
        messages.success(request, f"Refreshed all {len(matched)} size(s) from Printful.")
    elif matched:
        messages.warning(
            request,
            f"Refreshed {len(matched)} size(s); couldn't find a single match for: {', '.join(unmatched)}. "
            "Check the listing's color and size labels against the product in Printful.",
        )
    else:
        messages.error(
            request,
            "Printful's product has no sizes that match this listing's sizes"
            + (f" in color “{listing.color}”" if listing.color else "") + ".",
        )
    return redirect("shop:manage_listing_edit", pk=pk)


def _match_sizes(request, listing):
    """Look up this listing's color + sizes against its template's chosen Printful product and fill in each size's
    real variant id, saying what happened. A real outbound Printful call. Returns True when every size matched."""
    blueprint_id = listing.template.printful_blueprint_id
    if not blueprint_id:
        messages.error(
            request,
            "This listing's template has no Printful product chosen yet — "
            "set one on the Catalogue setup page first.",
        )
        return False
    if not listing.color:
        messages.error(request, "Set this listing's color first, then save and try again.")
        return False

    sizes = list(listing.sizes.all())
    if not sizes:
        messages.error(request, "This listing has no sizes, so there is nothing to match.")
        return False
    try:
        matches, unmatched, available_colors = listing_sync.match_variants(
            blueprint_id, listing.color, [s.label for s in sizes])
    except SupplierError as exc:
        messages.error(request, str(exc))
        return False

    for s in sizes:
        if s.label in matches:
            s.printful_catalog_variant_id = matches[s.label]
            s.save(update_fields=["printful_catalog_variant_id"])

    if not unmatched:
        messages.success(request, f"Matched all {len(matches)} size(s) to Printful variants.")
        return True

    # say which half is wrong: the color, or the size names
    if listing.color.strip().lower() not in {c.strip().lower() for c in available_colors}:
        messages.error(
            request,
            f"Printful has no color “{listing.color}” for this product. It has: "
            f"{', '.join(available_colors) or 'none found'}.",
        )
        return False
    names = ", ".join(f"“{' '.join(label.split())}”" for label in unmatched)   # shows stray tabs as spaces
    problem = (
        f"Printful has the color “{listing.color}”, but no size in it called {names}. Printful uses names like "
        "S, M, L, XL and 2XL. A listing keeps the size names it was created with, so if the template's sizes are "
        "wrong, correct them there and create the listing again.")
    if matches:
        messages.warning(request, f"Matched {len(matches)} size(s). {problem}")
    else:
        messages.error(request, problem)
    return False


@staff_member_required
@require_POST
def listing_match_printful_sizes(request, pk):
    """Match sizes on their own. A real outbound Printful call, made only when this is posted (the editor no
    longer has a button for it: Update Printful does this step itself)."""
    listing = get_object_or_404(Listing.objects.select_related("template"), pk=pk)
    _match_sizes(request, listing)
    return redirect("shop:manage_listing_edit", pk=pk)


@staff_member_required
@require_POST
def listing_update_printful(request, pk):
    """The one Printful action. Brings Printful in step with the listing as it is now, doing whichever steps are
    needed, in order: match any size that has no Printful variant yet, send the product (a first send, or a new
    version when it is already there) and read the size ids back if the reply lacked them. The page then asks for
    Printful's preview on its own (see listing_preview_panel). Real Printful calls, made only when this is posted.

    Printful's API can only build a product afresh, so an update is a NEW product named "Title 1.1.0" (the numbers
    say what changed: whole listing . front print . back print); the old one is left in the store for the curator
    to delete, and the message names it."""
    listing = get_object_or_404(Listing.objects.select_related("template", "design"), pk=pk)
    back = redirect("shop:manage_listing_edit", pk=pk)
    simulated = get_supplier().simulated
    if not listing.template.printful_blueprint_id and not simulated:
        messages.error(request, "This listing's template has no Printful product chosen yet — "
                                "set one on the Catalogue setup page first.")
        return back

    if not simulated and listing_sync.missing_catalog_sizes(listing):
        if not _match_sizes(request, listing):
            messages.error(request, "Nothing was sent to Printful, because not every size could be matched.")
            return back

    was_connected = listing.is_connected
    version = Version(listing.version_whole, listing.version_front, listing.version_back)
    legacy = was_connected and not (listing.printful_sent_front or listing.printful_sent_back)
    old_id = listing.printful_product_id
    old_name = (listing.design.title if legacy else product_name(listing.design.title, version)) if was_connected else ""
    try:
        listing_sync.sync_listing(listing, replace=was_connected)
    except SupplierError as exc:
        messages.error(request, f"Printful wouldn't {'create the new product' if was_connected else 'take the product'}: {exc}")
        return back

    new_name = product_name(listing.design.title, Version(listing.version_whole, listing.version_front, listing.version_back))
    if was_connected:
        messages.success(
            request,
            f"Printful now has “{new_name}” (product {listing.printful_product_id}). The old one, “{old_name}” "
            f"(product {old_id}), is still in your Printful store — delete it there once you've checked the new one.")
    else:
        messages.success(request, f"Sent to Printful as “{new_name}”.")
    _warn_if_sizes_lack_ids(request, listing)
    return redirect(reverse("shop:manage_listing_edit", args=[pk]) + "?preview=wait#printful")


@staff_member_required
@require_POST
def listing_preview_panel(request, pk):
    """The preview panel, read afresh from Printful (a read-only call) and returned for htmx to swap in. After an
    update the panel asks again on its own, every 20 seconds, up to five times, because Printful draws the preview
    a minute or so after a product is made; `n` counts the asks."""
    listing = get_object_or_404(Listing, pk=pk)
    try:
        n = max(0, int(request.GET.get("n", "0")))
    except ValueError:
        n = 0
    error = ""
    try:
        found = listing_sync.refresh_preview(listing)
    except SupplierError as exc:
        found, error = 0, str(exc)
    waiting = n + 1 if (not found and not error and request.GET.get("wait") and n < 5) else 0
    return render(request, "shop/manage/_preview_panel.html", {
        "listing": listing, "waiting": waiting, "error": error, "checked": True,
    })


MOCKUP_CHECKS = 8   # how many times (15 seconds apart) the panel asks whether the mockups are drawn


@staff_member_required
@require_POST
def listing_mockup_panel(request, pk):
    """Printful's mockups of the art on the shirt, front and back, returned for htmx to swap in.

    Posted with no `task`, it asks Printful to draw them (a real outbound call, made only on this press) and the
    panel then asks again on its own, with the job's key, until they are drawn. Needs no product on Printful,
    so it works before a first send."""
    listing = get_object_or_404(Listing.objects.select_related("template", "design"), pk=pk)
    task = request.GET.get("task", "")
    try:
        n = max(0, int(request.GET.get("n", "0")))
    except ValueError:
        n = 0
    error, working = "", 0
    try:
        if not task:
            task, working = listing_sync.start_mockups(listing), 1
        else:
            result = listing_sync.check_mockups(listing, task)
            if result.state == MOCKUP_WORKING:
                if n < MOCKUP_CHECKS:
                    working = n + 1
                else:
                    task, error = "", "Printful is taking a long time to draw them. Press Draw mockups to try again."
            elif result.state == MOCKUP_FAILED:
                task, error = "", result.reason
            else:
                task = ""
    except SupplierError as exc:
        task, error = "", str(exc)
    return render(request, "shop/manage/_mockup_panel.html", {
        "listing": listing, "task": task, "working": working, "error": error,
    })


@staff_member_required
@require_POST
def listing_set_status(request, pk):
    listing = get_object_or_404(Listing, pk=pk)
    new = request.POST.get("status")
    if new in Status.values:
        if new == Status.LIVE and not listing.sizes.exists():
            messages.error(request, "Add at least one size before publishing.")
        else:
            listing.status = new
            listing.save(update_fields=["status", "updated"])
            messages.success(request, f"{listing.design.title} is now {listing.get_status_display()}.")
    return redirect(request.POST.get("next") or "shop:manage_listings")


@staff_member_required
@require_POST
def listing_add_image(request, pk):
    listing = get_object_or_404(Listing, pk=pk)
    highest = listing.images.aggregate(m=Max("sort_order"))["m"]
    next_order = 0 if highest is None else highest + 1
    for f in request.FILES.getlist("image"):
        ListingImage.objects.create(
            listing=listing, image=f, kind=request.POST.get("kind", ListingImage.Kind.LIFESTYLE),
            sort_order=next_order,
        )
        next_order += 1
    messages.success(request, "Image added.")
    return redirect(reverse("shop:manage_listing_edit", args=[pk]) + "#imagery")


@staff_member_required
@require_POST
def listing_generate_mockups(request, pk):
    listing = get_object_or_404(Listing, pk=pk)
    if not get_supplier().simulated:
        # Real mockup generation (the supplier's async mockup task) isn't built.
        # This used to fall through to a real create-product call with no variants -- a real
        # (rejected) write to the live store and a crash page. Never reach the supplier here.
        messages.info(request, "Mockup generation from Printful isn't available yet. Upload product photos "
                               "in the Imagery section instead. Nothing was sent to Printful.")
        return redirect("shop:manage_listing_edit", pk=pk)
    # Simulated supplier only: fabricate a mockup image row for local development.
    ListingImage.objects.get_or_create(
        listing=listing, alt_text=f"{listing.design.title} mockup",
        defaults={"kind": ListingImage.Kind.MOCKUP, "sort_order": 0},
    )
    messages.info(request, "Mockups requested (mock).")
    return redirect("shop:manage_listing_edit", pk=pk)


@staff_member_required
@require_POST
def image_move(request, pk):
    """Reorder a listing's images: one step earlier/later, or straight to the front.
    The first image is the shop's cover (tiles, cart, landing card) and opens the
    carousel, so this is also how the cover is chosen. The whole set is renumbered
    0..n-1 each time, which also heals any duplicate sort values."""
    img = get_object_or_404(ListingImage, pk=pk)
    back = redirect(reverse("shop:manage_listing_edit", args=[img.listing_id]) + "#imagery")
    direction = request.POST.get("direction")
    if direction not in ("earlier", "later", "first"):
        messages.error(request, "Unknown way to move an image.")
        return back

    images = list(ListingImage.objects.filter(listing_id=img.listing_id))  # sort_order, id
    i = next(n for n, x in enumerate(images) if x.pk == img.pk)
    if direction == "first":
        images.insert(0, images.pop(i))
    else:
        j = i - 1 if direction == "earlier" else i + 1
        if 0 <= j < len(images):
            images[i], images[j] = images[j], images[i]
    for n, x in enumerate(images):
        x.sort_order = n
    ListingImage.objects.bulk_update(images, ["sort_order"])
    return back


@staff_member_required
@require_POST
def image_delete(request, pk):
    img = get_object_or_404(ListingImage, pk=pk)
    listing_pk = img.listing_id
    img.delete()
    return redirect(reverse("shop:manage_listing_edit", args=[listing_pk]) + "#imagery")
