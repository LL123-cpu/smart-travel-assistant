import unittest

from travel_frontend_styles import (
    TRAVEL_ADVISOR_CHAT_HEIGHT,
    TRAVEL_ADVISOR_CHAT_KEY,
    build_sidebar_profile_card,
    build_travel_advisor_scroll_css,
)


class TravelFrontendStylesTests(unittest.TestCase):
    def test_build_travel_advisor_scroll_css_targets_keyed_chat_container(self):
        css = build_travel_advisor_scroll_css(TRAVEL_ADVISOR_CHAT_KEY)

        self.assertIn(f".st-key-{TRAVEL_ADVISOR_CHAT_KEY}", css)
        self.assertIn("stVerticalBlockBorderWrapper", css)
        self.assertIn("::-webkit-scrollbar", css)
        self.assertIn("scrollbar-width: auto", css)
        self.assertIn("scrollbar-gutter: stable", css)
        self.assertIn("@media (max-width: 768px)", css)

    def test_chat_height_is_large_enough_for_long_answers(self):
        self.assertGreaterEqual(TRAVEL_ADVISOR_CHAT_HEIGHT, 540)

    def test_build_sidebar_profile_card_uses_compact_local_markup(self):
        html = build_sidebar_profile_card("traveler", "普通游客", "自然风光")

        self.assertIn("sidebar-profile-card", html)
        self.assertIn("flex-wrap: nowrap", html)
        self.assertIn("white-space: nowrap", html)
        self.assertIn("traveler", html)
        self.assertIn("普通游客", html)
        self.assertIn("自然风光", html)
        self.assertNotIn("ui-avatars.com", html)
        self.assertNotIn(">TR<", html)

    def test_build_sidebar_profile_card_escapes_user_text(self):
        html = build_sidebar_profile_card("<script>", "VIP会员", "美食&购物")

        self.assertIn("&lt;script&gt;", html)
        self.assertIn("美食&amp;购物", html)
        self.assertNotIn("<script>", html)


if __name__ == "__main__":
    unittest.main()
