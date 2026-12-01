"""Printful's mockups of the art on the shirt, front and back, and the artwork previews in the listing editor.
Stub replies only: nothing here talks to Printful."""

import os
import tempfile
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.test import Client, TestCase, override_settings

from . import printful
from .models import Design, Listing, ListingPrint, ListingSize, ProductTemplate
from .supplier_bridge import mockup_files_for
from .tests_multi_print import PNG

MOCKUP_HOST = "https://printful-upload.test/tmp"


def blanks():
    return {"product": {"id": 586}, "variants": [
        {"id": 4012, "size": "M", "color": "Black"}, {"id": 4013, "size": "L", "color": "Black"},
        {"id": 4112, "size": "M", "color": "White"}]}


def stub_client(tasks=None, start_error=None):
    """A Printful client that answers from canned data. `tasks` maps a job key to the reply for reading it."""
    client = mock.MagicMock(is_mock=False)
    client.catalog_variants.return_value = blanks()
    client.print_files.return_value = {"printfiles": [{"printfile_id": 1, "width": 1800, "height": 2400}],
                                       "variant_printfiles": [{"variant_id": 1, "placements": {"front": 1, "back": 1}}]}
    if start_error:
        client.create_mockup_task.side_effect = printful.PrintfulError(start_error)
    else:
        client.create_mockup_task.return_value = {"task_key": "gt-100", "status": "pending"}
    client.get_mockup_task.side_effect = lambda key: (tasks or {}).get(key, {"status": "pending"})
    return client


DONE = {"status": "completed", "mockups": [
    {"placement": "back", "mockup_url": f"{MOCKUP_HOST}/back.jpg"},
    {"placement": "front", "mockup_url": f"{MOCKUP_HOST}/front.jpg"}]}


class Base(TestCase):
    def setUp(self):
        cache.clear()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(override_settings(
            MEDIA_ROOT=os.path.join(tmp.name, "public"), PRIVATE_MEDIA_ROOT=os.path.join(tmp.name, "private"),
            STAFF_2FA_REQUIRED=False))
        self.c = Client()
        self.c.force_login(get_user_model().objects.create_user("cur", password="x-12345-yz", is_staff=True))
        self.tpl = ProductTemplate.objects.create(name="Tee", product_type="tee", print_placement="front",
                                                  printful_blueprint_id="586")

    def design(self, title="Wanderer", art=True, name=None, data=PNG):
        d = Design.objects.create(title=title)
        if art:
            d.artwork.save(name or f"{title.lower()}.png", ContentFile(data), save=True)
        return d

    def listing(self, color="Black", **kw):
        listing = Listing.objects.create(design=self.design(), template=self.tpl, product_type="tee", color=color, **kw)
        ListingSize.objects.create(listing=listing, label="M")
        ListingSize.objects.create(listing=listing, label="L")
        return listing

    def panel(self, listing, client, query=""):
        with mock.patch.object(printful, "get_client", return_value=client):
            return self.c.post(f"/manage/listings/{listing.pk}/mockup-panel/{query}")


class FilesTests(Base):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(printful, "get_client", return_value=stub_client()))

    def test_a_full_size_centred_print_is_fitted_to_the_area_with_a_box(self):
        (front,) = mockup_files_for(self.listing())
        box = front.box
        self.assertEqual((front.placement, box.area_width, box.area_height), ("front", 1800, 2400))
        self.assertEqual((box.left, box.top, box.width, box.height), (0, 300, 1800, 1800))   # square art, centred

    def test_a_positioned_raster_print_is_the_whole_area_because_the_link_already_places_it(self):
        listing = self.listing(print_scale_pct=30, print_position="top_left")
        (front,) = mockup_files_for(listing)
        self.assertEqual((front.box.left, front.box.top, front.box.width, front.box.height), (0, 0, 1800, 2400))
        self.assertIn("/", front.url)

    def test_a_positioned_svg_goes_raw_with_its_box_for_the_supplier_to_place(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"></svg>'
        listing = self.listing(print_scale_pct=50)
        listing.design.artwork.save("wide.svg", ContentFile(svg), save=True)
        (front,) = mockup_files_for(listing)
        self.assertEqual((front.box.width, front.box.height), (900, 450))

    def test_front_and_back_are_both_drawn_and_a_print_without_artwork_is_skipped(self):
        listing = self.listing()
        ListingPrint.objects.create(listing=listing, placement="back", design=self.design("Back"), scale_pct=60)
        ListingPrint.objects.create(listing=listing, placement="left_chest", design=self.design("Empty", art=False))
        self.assertEqual([f.placement for f in mockup_files_for(listing)], ["front", "back"])
        self.assertTrue(all(f.box for f in mockup_files_for(listing)))


class StoredMockupTests(Base):
    def test_old_or_odd_stored_values_never_break_anything(self):
        listing = self.listing()
        for junk in ({}, [], "x", None, {"images": "no"}, {"images": [None, 5, {"url": "https://files.cdn.printful.com/"}]}):
            listing.printful_mockups = junk
            self.assertEqual(listing.mockup_images, [], junk)
            self.assertFalse(listing.mockups_out_of_date)
            self.assertIsNone(listing.mockups_drawn)

    def test_they_are_out_of_date_once_the_shirt_colour_or_a_print_changes(self):
        listing = self.listing()
        listing.printful_mockups = {"images": [{"label": "Front", "url": f"{MOCKUP_HOST}/a.jpg"}],
                                    "for": listing.mockup_signature()}
        self.assertFalse(listing.mockups_out_of_date)
        listing.color = "White"
        self.assertTrue(listing.mockups_out_of_date)
        listing.color = "Black"
        listing.print_scale_pct = 50
        self.assertTrue(listing.mockups_out_of_date)
        listing.print_scale_pct = 100
        self.assertFalse(listing.mockups_out_of_date)

    def test_replacing_the_artwork_makes_them_out_of_date(self):
        listing = self.listing()
        listing.printful_mockups = {"images": [{"label": "Front", "url": f"{MOCKUP_HOST}/a.jpg"}],
                                    "for": listing.mockup_signature()}
        listing.design.artwork_version += 1
        self.assertTrue(listing.mockups_out_of_date)


class PanelTests(Base):
    def test_pressing_the_button_asks_printful_to_draw_and_the_panel_comes_back_for_the_result(self):
        listing = self.listing()
        client = stub_client()
        r = self.panel(listing, client)
        self.assertEqual(r.status_code, 200)
        blueprint, payload = client.create_mockup_task.call_args.args
        self.assertEqual(blueprint, 586)
        self.assertEqual(payload["variant_ids"], [4012])                       # M in Black, the listing's own color
        self.assertEqual([f["placement"] for f in payload["files"]], ["front"])
        self.assertTrue(payload["files"][0]["image_url"].startswith("http"))
        self.assertContains(r, "Printful is drawing the mockups")
        self.assertContains(r, f"/manage/listings/{listing.pk}/mockup-panel/?task=gt-100&amp;n=1")
        self.assertContains(r, 'hx-trigger="load delay:15s"')

    def test_nothing_is_drawn_for_a_color_in_another_shades_blank(self):
        listing = self.listing(color="White")
        client = stub_client()
        self.panel(listing, client)
        self.assertEqual(client.create_mockup_task.call_args.args[1]["variant_ids"], [4112])

    def test_a_finished_job_shows_front_then_back_and_keeps_them(self):
        listing = self.listing()
        r = self.panel(listing, stub_client(tasks={"gt-100": DONE}), "?task=gt-100&n=2")
        html = r.content.decode()
        self.assertLess(html.index(f"{MOCKUP_HOST}/front.jpg"), html.index(f"{MOCKUP_HOST}/back.jpg"))
        self.assertNotIn("hx-trigger", html)                                  # done: no more asking
        listing.refresh_from_db()
        self.assertEqual([p["label"] for p in listing.mockup_images], ["Front", "Back"])
        self.assertFalse(listing.mockups_out_of_date)
        self.assertIsNotNone(listing.mockups_drawn)

    def test_a_job_still_being_drawn_asks_again_with_the_count_one_higher(self):
        listing = self.listing()
        r = self.panel(listing, stub_client(), "?task=gt-100&n=3")
        self.assertContains(r, "?task=gt-100&amp;n=4")

    def test_it_gives_up_after_a_while_and_says_so(self):
        listing = self.listing()
        r = self.panel(listing, stub_client(), "?task=gt-100&n=8")
        self.assertContains(r, "taking a long time")
        self.assertNotContains(r, "hx-trigger")

    def test_a_failed_job_says_why(self):
        listing = self.listing()
        r = self.panel(listing, stub_client(tasks={"gt-100": {"status": "failed", "error": "The file is too small"}}),
                       "?task=gt-100")
        self.assertContains(r, "The file is too small")
        self.assertNotContains(r, "hx-trigger")

    def test_a_refusal_is_reported_not_a_crash(self):
        r = self.panel(self.listing(), stub_client(start_error="Rate limit"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Rate limit")

    def test_a_job_key_that_is_not_plain_is_refused_before_anything_is_asked(self):
        client = stub_client()
        r = self.panel(self.listing(), client, "?task=../orders")
        self.assertContains(r, "isn&#x27;t a Printful mockup job")
        client.get_mockup_task.assert_not_called()

    def test_a_listing_with_nothing_to_draw_says_so_and_asks_nothing(self):
        listing = self.listing()
        listing.design.artwork.delete()
        client = stub_client()
        self.assertContains(self.panel(listing, client), "no artwork to draw")
        client.create_mockup_task.assert_not_called()

    def test_a_template_with_no_shirt_chosen_says_so(self):
        listing = self.listing()
        self.tpl.printful_blueprint_id = ""
        self.tpl.save()
        client = stub_client()
        self.assertContains(self.panel(listing, client), "no Printful product chosen")
        client.create_mockup_task.assert_not_called()

    def test_post_only_and_staff_only(self):
        listing = self.listing()
        self.assertEqual(self.c.get(f"/manage/listings/{listing.pk}/mockup-panel/").status_code, 405)
        self.assertNotEqual(Client().post(f"/manage/listings/{listing.pk}/mockup-panel/").status_code, 200)

    def test_hostile_stored_urls_cannot_break_out_of_the_page(self):
        listing = self.listing()
        listing.printful_mockups = {"images": [{"label": '"><script>alert(1)</script>',
                                                "url": 'https://x.test/a.png"><script>x</script>'}]}
        listing.save()
        html = self.c.get(f"/manage/listings/{listing.pk}/").content.decode()
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertNotIn("<script>x</script>", html)


class EditorTests(Base):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(printful, "get_client", return_value=stub_client()))

    def test_the_editor_has_the_mockup_fold_and_says_when_none_are_drawn(self):
        page = self.c.get(f"/manage/listings/{self.listing().pk}/")
        self.assertContains(page, "Mockups: front and back")
        self.assertContains(page, "Not drawn yet")
        self.assertContains(page, "Draw mockups")

    def test_stored_mockups_show_and_an_out_of_date_set_is_flagged(self):
        listing = self.listing()
        listing.printful_mockups = {"images": [{"label": "Front", "url": f"{MOCKUP_HOST}/front.jpg"}],
                                    "for": "old", "drawn": "2026-12-01T10:00:00+00:00"}
        listing.save()
        page = self.c.get(f"/manage/listings/{listing.pk}/")
        self.assertContains(page, f'src="{MOCKUP_HOST}/front.jpg"')
        self.assertContains(page, "drawn before the shirt, color or a print changed")
        self.assertContains(page, "out of date")

    def test_the_main_print_shows_its_artwork_in_the_artwork_tile(self):
        listing = self.listing(print_scale_pct=60, print_position="top_left")
        page = self.c.get(f"/manage/listings/{listing.pk}/")
        self.assertContains(page, f'src="/manage/designs/{listing.design.pk}/artwork/?v=0"')
        self.assertContains(page, "main print")
        self.assertContains(page, "60%")

    def test_each_extra_print_shows_its_own_artwork_or_the_main_one(self):
        listing = self.listing()
        logo = self.design("Logo")
        ListingPrint.objects.create(listing=listing, placement="back", design=logo, scale_pct=40)
        ListingPrint.objects.create(listing=listing, placement="left_chest", scale_pct=30)
        html = self.c.get(f"/manage/listings/{listing.pk}/").content.decode()
        self.assertIn(f"/manage/designs/{logo.pk}/artwork/?v=0", html)
        self.assertEqual(html.count(f'src="/manage/designs/{listing.design.pk}/artwork/?v=0"'), 2)   # main + left chest

    def test_a_design_with_no_artwork_file_says_so_instead_of_a_broken_picture(self):
        listing = self.listing()
        listing.design.artwork.delete()
        page = self.c.get(f"/manage/listings/{listing.pk}/")
        self.assertContains(page, "No artwork file yet for the main print")

    def test_the_artwork_picture_is_served_to_staff_only(self):
        listing = self.listing()
        url = f"/manage/designs/{listing.design.pk}/artwork/"
        served = self.c.get(url)
        self.assertEqual(served.status_code, 200)
        served.close()                                   # a streamed file stays open (and undeletable on Windows) until closed
        self.assertNotEqual(Client().get(url).status_code, 200)
