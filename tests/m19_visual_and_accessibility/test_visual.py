"""Module 19, part 1: visual testing.

Lesson: course/06-advanced-playwright/19-visual-and-accessibility-testing.md

Functional assertions cannot see that a button has slid under the footer or
that the price is now white on white. A visual test can: it compares a
screenshot with an approved "baseline" image and fails when too many pixels
differ.

The first half of this file tests the comparison algorithm itself with tiny
generated images (no browser). The second half uses it on the real store.

    pytest -m visual                      run the visual tests
    pytest -m visual --update-snapshots   approve what the page looks like now
"""

import io

import pytest
from PIL import Image
from playwright.sync_api import Page, expect

from framework.api import ForkMartApi
from framework.data import PRODUCTS
from framework.pages import CartPage, LoginPage
from framework.utils.visual import SnapshotMismatch, assert_matches_baseline, compare_images

# --------------------------------------------------------------------------
# How the comparison works (pure Python, no browser)
# --------------------------------------------------------------------------


def png(colour, size=(20, 10), dot=None) -> bytes:
    """Build a tiny PNG in memory: one flat colour, optionally with one odd pixel."""
    image = Image.new("RGB", size, colour)
    if dot:
        image.putpixel(dot[0], dot[1])
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_identical_images_have_no_differing_pixels():
    result = compare_images(png("white"), png("white"))
    assert (result.same_size, result.differing_pixels, result.diff_ratio) == (True, 0, 0.0)


def test_one_changed_pixel_is_counted():
    result = compare_images(png("white"), png("white", dot=((3, 4), (255, 0, 0))))
    assert result.differing_pixels == 1
    assert result.total_pixels == 200
    assert result.diff_ratio == pytest.approx(0.005)
    # The diff image marks exactly that pixel in red.
    assert result.diff_image.getpixel((3, 4)) == (255, 0, 0)


def test_tiny_colour_differences_are_tolerated():
    """Anti-aliasing shifts colours by a few units. That is not a visual change."""
    almost_white = png((250, 250, 250))
    assert compare_images(png("white"), almost_white).differing_pixels == 0
    assert compare_images(png("white"), almost_white, channel_tolerance=2).differing_pixels == 200


def test_images_of_different_sizes_never_match():
    result = compare_images(png("white", size=(20, 10)), png("white", size=(20, 11)))
    assert result.same_size is False
    assert result.diff_ratio == 1.0


def test_the_baseline_workflow(tmp_path):
    baseline = tmp_path / "snapshots" / "button.png"

    # 1. No baseline yet: the first screenshot becomes the baseline.
    assert assert_matches_baseline(png("white"), baseline) == "created"
    assert baseline.exists()

    # 2. The same picture again: it matches.
    assert assert_matches_baseline(png("white"), baseline) == "matched"

    # 3. The page changed: the comparison fails and leaves evidence behind.
    with pytest.raises(SnapshotMismatch, match="200 of 200 pixels differ"):
        assert_matches_baseline(png("black"), baseline, failure_dir=tmp_path / "out")
    assert (tmp_path / "out" / "button-actual.png").exists()
    assert (tmp_path / "out" / "button-diff.png").exists()

    # 4. The change was intended: approve it by updating the baseline.
    assert assert_matches_baseline(png("black"), baseline, update=True) == "updated"
    assert assert_matches_baseline(png("black"), baseline) == "matched"


def test_a_small_difference_can_be_allowed(tmp_path):
    baseline = tmp_path / "b.png"
    assert_matches_baseline(png("white"), baseline)
    one_pixel_off = png("white", dot=((0, 0), (0, 0, 0)))  # 1 of 200 pixels = 0.5%

    assert assert_matches_baseline(one_pixel_off, baseline, max_diff_ratio=0.01) == "matched"
    with pytest.raises(SnapshotMismatch):
        assert_matches_baseline(one_pixel_off, baseline, max_diff_ratio=0.001)


# --------------------------------------------------------------------------
# Visual tests of the store
# --------------------------------------------------------------------------
#
# Baselines live in __snapshots__/<browser>-<operating system>/ next to this
# file. On a platform with no baseline yet, the test saves one and reports
# itself as SKIPPED. Run it a second time to see it compare and pass.
#
# Rules that keep visual tests stable:
#   * screenshot an ELEMENT, not the page: smaller area, fewer reasons to change
#   * make the content deterministic first (fixed cart, no dates, no random data)
#   * wait until the page has settled before the screenshot
#   * animations are finished and the text cursor hidden (assert_snapshot does both)


@pytest.mark.visual
def test_the_cart_summary_looks_as_approved(page: Page, shop_api: ForkMartApi, assert_snapshot):
    shop_api.add_to_cart(PRODUCTS.MUG.id, 2)
    shop_api.apply_promo("WELCOME10")
    cart = CartPage(page).open()
    cart.summary.wait_until_priced()
    expect(cart.summary.total).to_have_text("$31.09")  # content is as expected...

    assert_snapshot(cart.summary.root, "cart-summary")  # ...now check how it LOOKS


@pytest.mark.visual
def test_the_login_form_looks_as_approved(page: Page, assert_snapshot):
    login = LoginPage(page).open()
    expect(login.submit_button).to_be_visible()
    assert_snapshot(login.form, "login-form")


@pytest.mark.visual
def test_a_visual_test_catches_what_a_functional_test_cannot(
    page: Page, shop_api: ForkMartApi, tmp_path
):
    """Break the styling on purpose and prove the comparison notices.

    Every functional assertion on this page would still pass: the total is
    still "$31.09", it is merely invisible.

    This test keeps its OWN baseline in a temporary folder, for two reasons:
    it then needs no committed image (so it runs, instead of skipping, on a
    machine that has none), and ``--update-snapshots`` cannot overwrite the
    approved baseline of the real cart-summary test with the broken picture.
    """
    shop_api.add_to_cart(PRODUCTS.MUG.id, 2)
    shop_api.apply_promo("WELCOME10")
    cart = CartPage(page).open()
    cart.summary.wait_until_priced()

    def screenshot() -> bytes:
        return cart.summary.root.screenshot(animations="disabled", caret="hide")

    baseline = tmp_path / "cart-summary.png"
    # "Approve" how the cart looks now, then show the comparison is stable.
    assert assert_matches_baseline(screenshot(), baseline) == "created"
    assert assert_matches_baseline(screenshot(), baseline) == "matched"

    page.add_style_tag(content="[data-testid='total'] { color: transparent !important; }")
    expect(cart.summary.total).to_have_text("$31.09")  # functionally "fine"

    with pytest.raises(SnapshotMismatch):
        assert_matches_baseline(screenshot(), baseline, failure_dir=tmp_path / "out")
