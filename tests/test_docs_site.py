"""Keep the static documentation landing page's local links valid."""
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit


class SiteParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        for attribute in ("href", "src"):
            if attribute in values:
                self.links.append(values[attribute])


class DocumentationSiteTests(unittest.TestCase):
    def test_local_links_and_anchors(self):
        docs = Path(__file__).resolve().parents[1] / "docs"
        parser = SiteParser()
        parser.feed((docs / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(len(parser.ids), len(set(parser.ids)))
        for link in parser.links:
            target = urlsplit(link)
            if target.scheme or target.netloc:
                self.assertEqual(target.scheme, "https", link)
                continue
            if target.path:
                path = (docs / unquote(target.path)).resolve()
                self.assertTrue(path.is_relative_to(docs), link)
                self.assertTrue(path.is_file(), link)
            elif target.fragment:
                self.assertIn(target.fragment, parser.ids, link)
        self.assertTrue((docs / ".nojekyll").is_file())
