"""The home page: hero, flash offer, featured products, recommendations."""

from __future__ import annotations

from playwright.sync_api import Page

from framework.components import ProductCard

from .base_page import BasePage


class HomePage(BasePage):
    path = "/"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.browse_all_link = page.get_by_role("link", name="Browse all products")
        self.featured_cards = page.get_by_test_id("featured-products").get_by_test_id(
            "product-card"
        )
        self.recommendations = page.get_by_test_id("recommendations")
        self.recommendation_cards = page.get_by_test_id("recommendations-list").get_by_test_id(
            "product-card"
        )
        self.recommendations_loading = page.get_by_test_id("recommendations-loading")
        self.recommendations_error = page.get_by_test_id("recommendations-error")
        self.flash_status = page.get_by_test_id("flash-status")
        self.flash_countdown = page.get_by_test_id("flash-countdown")
        self.promo_modal = page.get_by_role("dialog", name="10% off your first order")
        self.promo_close_button = self.promo_modal.get_by_role("button", name="No thanks")
        self.newsletter_email = page.get_by_label("Newsletter email")
        self.newsletter_button = page.get_by_role("button", name="Subscribe")
        self.newsletter_message = page.get_by_test_id("newsletter-message")
        self.cookie_notice = page.get_by_role("region", name="Cookie notice")
        self.cookie_dismiss_button = self.cookie_notice.get_by_role("button", name="Got it")

    def featured(self, name: str) -> ProductCard:
        """The featured tile for the product with exactly this name."""
        return ProductCard(self.featured_cards.filter(has_text=name))

    def subscribe(self, email: str) -> None:
        self.newsletter_email.fill(email)
        self.newsletter_button.click()
