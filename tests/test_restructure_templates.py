import unittest

from scripts.restructure_templates import rewrite_text


class RewriteTests(unittest.TestCase):
    def test_url_for_prefixed(self):
        text, warn = rewrite_text("<a href=\"{{ url_for('history_list') }}\">{{ url_for(\"facts_edit\", fid=f.id) }}")
        self.assertIn("url_for('history.history_list')", text)
        self.assertIn('url_for("facts.facts_edit", fid=f.id)', text)
        self.assertEqual(warn, [])

    def test_static_untouched_and_unknown_warned(self):
        text, warn = rewrite_text("{{ url_for('static', filename='x.png') }}{{ url_for('nope') }}")
        self.assertIn("url_for('static'", text)
        self.assertEqual(warn, ["unknown endpoint in url_for: nope"])

    def test_auth_renames(self):
        text, _ = rewrite_text("{{ url_for('login') }} {{ url_for('logout') }} {{ url_for('register') }}")
        self.assertIn("auth.sign_in", text)
        self.assertIn("auth.sign_out", text)
        self.assertIn("auth.sign_up", text)

    def test_request_endpoint_comparison(self):
        text, _ = rewrite_text("{% if request.endpoint == 'infer' %}active{% endif %}")
        self.assertIn("request.endpoint == 'inference.infer'", text)

    def test_already_prefixed_is_idempotent(self):
        once, _ = rewrite_text("{{ url_for('rules_list') }}")
        twice, warn = rewrite_text(once)
        self.assertEqual(once, twice)
        self.assertEqual(warn, [])


if __name__ == "__main__":
    unittest.main()
