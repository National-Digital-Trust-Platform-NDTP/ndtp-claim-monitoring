"""
Checks the Telegram HTML parser offline, using markup that mirrors the real
t.me/s/<channel> preview page.   Run: python -m tests.test_telegram_parser
"""

from collectors.telegram_collector import _parse_channel_html, _parse_views

SAMPLE_HTML = """
<div class="tgme_widget_message_wrap">
  <div class="tgme_widget_message" data-post="kompascomupdate/14020">
    <div class="tgme_widget_message_text js-message_text"><b>Bus Tabrak Truk di Tol</b><br>Sopir tewas.</div>
    <span class="tgme_widget_message_views">1.11K</span>
    <a class="tgme_widget_message_date"><time class="time" datetime="2026-09-20T11:00:00+00:00">11:00</time></a>
  </div>
</div>
<div class="tgme_widget_message_wrap">
  <div class="tgme_widget_message" data-post="kompascomupdate/14099">
    <span class="tgme_widget_message_views">300</span>
  </div>
</div>
"""


def test_views_parsing():
    assert _parse_views("1.11K") == 1110
    assert _parse_views("2.5M") == 2_500_000
    assert _parse_views("709") == 709
    assert _parse_views(None) == 0


def test_parse_skips_media_only_posts():
    items = _parse_channel_html(SAMPLE_HTML, "kompascomupdate", "id")
    assert len(items) == 1
    assert items[0]["url"] == "https://t.me/kompascomupdate/14020"
    assert items[0]["engagement"] == 1110
    assert items[0]["published_at"] == "2026-09-20T11:00:00+00:00"


if __name__ == "__main__":
    test_views_parsing()
    test_parse_skips_media_only_posts()
    print("ALL TESTS PASSED")
