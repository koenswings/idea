#!/usr/bin/env python3
"""Tests for md-to-pdf.py label-block preparation.

IDEA docs are hard-wrapped, so the generator must split metadata enumerations
without turning ordinary paragraph wrapping into line breaks.
"""
import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "md2pdf", Path(__file__).resolve().parent / "md-to-pdf.py"
)
m2p = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m2p)


def labels_in_order(html):
    """Return the **Label:** texts that start each doc-meta / standalone field."""
    import re
    return re.findall(r'<strong>([^<]+)</strong>', html)


class PrepareMarkdownTests(unittest.TestCase):
    def test_middot_joined_labels_become_separate_paragraphs(self):
        md = (
            "# Title\n\n"
            "**Status:** Draft (written from the ground up, 25 November 2026) "
            "· **Maintained by:** Steve (Lead Bot) "
            "· **Audience:** IDEA partners, field coordinators, new team members "
            "and engineers\n\n"
            "This document explains how IDEA works.\n"
        )
        html = m2p.markdown_to_body(md)
        self.assertIn('class="doc-meta"', html)
        self.assertEqual(
            labels_in_order(html)[:3],
            ["Status:", "Maintained by:", "Audience:"],
        )
        # Each field is its own paragraph inside the meta block.
        meta = html.split('class="doc-meta"')[1].split("</div>")[0]
        self.assertEqual(meta.count("<p>"), 3)
        self.assertNotIn(" · ", meta)

    def test_consecutive_label_lines_without_blank_lines(self):
        md = (
            "**Author:** Steve (Lead Bot)\n"
            "**Date:** 2026-10-15\n"
            "**Status:** Draft\n"
        )
        html = m2p.markdown_to_body(md)
        self.assertIn('class="doc-meta"', html)
        self.assertEqual(
            labels_in_order(html),
            ["Author:", "Date:", "Status:"],
        )
        self.assertEqual(html.count("<p>"), 3)

    def test_already_separated_labels_stay_separate(self):
        md = "**Author:** Steve\n\n**Date:** 2026-10-15\n\n**Status:** Draft\n"
        html = m2p.markdown_to_body(md)
        self.assertEqual(labels_in_order(html), ["Author:", "Date:", "Status:"])
        self.assertEqual(html.count("<p>"), 3)

    def test_hard_wrapped_prose_stays_one_paragraph_without_breaks(self):
        md = (
            "This document explains *how IDEA works and why it is built the way it is*. "
            "It stays at the level of\n"
            "concepts, views and principles. It does not replace the detailed, "
            "as-implemented technical documents:\n"
            "the Engine's ARCHITECTURE.md.\n"
        )
        html = m2p.markdown_to_body(md)
        self.assertEqual(html.count("<p>"), 1)
        self.assertNotIn("<br", html)
        self.assertNotIn("doc-meta", html)
        self.assertIn("level of\nconcepts", html)

    def test_middot_inside_a_value_is_not_split(self):
        md = "**Status:** Approved · Implemented\n"
        html = m2p.markdown_to_body(md)
        self.assertNotIn("doc-meta", html)
        self.assertEqual(html.count("<p>"), 1)
        self.assertIn("Approved · Implemented", html)

    def test_fenced_code_is_left_alone(self):
        md = (
            "Intro\n\n"
            "```\n"
            "**Status:** Draft · **Maintained by:** Steve\n"
            "**Author:** Atlas\n"
            "```\n"
        )
        html = m2p.markdown_to_body(md)
        self.assertNotIn("doc-meta", html)
        # The fenced text is still one code block, not split into fields.
        self.assertIn("<pre", html)
        self.assertIn("**Status:** Draft · **Maintained by:** Steve", html)
        self.assertIn("**Author:** Atlas", html)

    def test_table_cells_are_left_alone(self):
        md = (
            "| Field | Value |\n"
            "|---|---|\n"
            "| **Status:** Draft · **Author:** Steve | keep |\n"
        )
        html = m2p.markdown_to_body(md)
        self.assertNotIn("doc-meta", html)
        self.assertIn("<table", html)
        self.assertIn("Draft ·", html)

    def test_wrapped_label_value_then_next_label(self):
        md = (
            "**Author:** Steve (Lead Bot)\n"
            "**Status:** Draft (revised after review: one Console shortcut, no app\n"
            "icons)\n"
            "**Follows:** student-client-image.md\n"
        )
        html = m2p.markdown_to_body(md)
        self.assertEqual(
            labels_in_order(html),
            ["Author:", "Status:", "Follows:"],
        )
        self.assertIn("no app\nicons", html)
        self.assertEqual(html.count("<p>"), 3)

    def test_inline_bold_without_colon_is_not_a_field(self):
        md = (
            "**IDEA** (Initiative for Digital Education in Africa) brings digital "
            "learning to rural schools that have\n"
            "**no reliable internet, unreliable electricity and no IT staff**.\n"
        )
        html = m2p.markdown_to_body(md)
        self.assertEqual(html.count("<p>"), 1)
        self.assertNotIn("doc-meta", html)


if __name__ == "__main__":
    unittest.main()
