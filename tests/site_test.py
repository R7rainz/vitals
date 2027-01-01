"""Checks the documentation page: it can be made from the guide as it is, and a guide with a fault makes none.
Usage: python3 tests/site_test.py"""
import os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{ROOT}/docs/site")
import build

GUIDE = build.read("docs/GUIDE.md")


class Site(unittest.TestCase):
    def wrong(self, old, new):
        self.assertTrue(old in GUIDE, f"the guide has no {old}")
        return " ".join(build.build(GUIDE.replace(old, new))[1])

    def test_the_guide_as_it_is(self):
        page, wrong = build.build(GUIDE)
        self.assertEqual(wrong, [])
        self.assertTrue('<blockquote class="copies" id="get-to-know-a-project-1"' in page, "what one says to an agent is not marked")

    def test_a_link_to_nowhere(self):
        self.assertIn("#nowhere", self.wrong("(#add-an-api-key)", "(#nowhere)"))
        with self.assertRaises(SystemExit):
            build.build(GUIDE.replace("(STATUS.md)", "(GONE.md)"))

    def test_a_link_from_before(self):
        self.assertIn("#numbers leads nowhere", self.wrong("### Numbers\n", "### Figures\n"))

    def test_a_section_that_is_not_in_the_list(self):
        self.assertIn('"Accounts"', self.wrong("- [Accounts](#accounts)\n", ""))

    def test_what_the_program_has_and_the_guide_forgot(self):
        self.assertIn("command /undo", self.wrong("`/undo", "`/redo"))
        self.assertIn("command /redo that is gone", self.wrong("| `/undo` |", "| `/redo` |"))
        self.assertIn("command /clear", self.wrong("`/clear`", "nothing"))
        self.assertIn("vitals list", self.wrong("`vitals list`", "`vitals lost`"))
        gone = self.wrong("| `hints` |", "| `hunts` |")
        self.assertIn("setting hints is not", gone)
        self.assertIn("setting hunts that is gone", gone)
        self.assertIn("setting slots is 8", self.wrong("After `vitals restart` | 8 |", "After `vitals restart` | 9 |"))
        self.assertIn("key u for undo", self.wrong("| `u` |", "| `U` |"))

    def test_lines_to_paste_have_no_comment(self):
        for name in ("README.md", "CONTRIBUTING.md", "docs/GUIDE.md"):  # the terminal of a Mac takes the words after # for arguments
            for block in re.findall(r"^ *```sh\n(.*?)^ *```", build.read(name), re.M | re.S):
                self.assertNotRegex(block, r"(?m)(^|\s)#", name)

    def test_the_colours_can_be_read(self):
        def light(colour):
            parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            r, g, b = [p / 12.92 if p <= .04045 else ((p + .055) / 1.055) ** 2.4 for p in parts]
            return .2126 * r + .7152 * g + .0722 * b + .05
        settings = re.findall(r":root \{\s*(--ground:.*)", build.read("docs/site/page.css"))
        self.assertEqual(len(settings), 1)
        colours = dict(re.findall(r"--(\w+): (#[0-9A-F]{6});", settings[0]))
        self.assertEqual(len(colours), 6)
        # Text also stands on what can be copied and on what was folded away.
        sheets = re.findall(r"--(?:card|sheet): (#[0-9A-F]{6});", build.read("docs/site/page.css"))
        self.assertEqual(len(sheets), 2)
        for ground in (colours.pop("ground"), *sheets):
            for name, colour in colours.items():
                self.assertGreaterEqual(light(colour) / light(ground), 4.5, f"{name} {colour} on {ground}")

    def test_a_picture_has_its_size_and_says_what_it_shows(self):
        page, _ = build.build(GUIDE)
        shown = re.findall(r'<img src="media/([\w-]+)\.png" width="\d+" height="\d+" alt="[^"]{40,}" loading="lazy"', page)
        self.assertEqual(len(shown), page.count("<img"))
        for name in shown:
            for file in os.listdir(f"{ROOT}/docs/media/guide"):
                if file.startswith((name + ".", name + "-phone.")):
                    # The heartbeat has 14 pictures a second, and each look a ground of its own. One loads only once it is in sight.
                    self.assertLess(os.path.getsize(f"{ROOT}/docs/media/guide/{file}"), 300_000 if file.endswith("png") else 520_000, file)
        with self.assertRaises(SystemExit):
            build.build(GUIDE.replace("media/guide/team.gif", "media/guide/gone.gif"))

    def test_what_is_folded_away_can_be_linked_and_has_an_end(self):
        page, _ = build.build(GUIDE)
        folded = "".join(re.findall(r"<details .*?</details>", page))
        self.assertRegex(folded, r'<ul id="answer-a-helper-\d+"><li>While helpers work')
        with self.assertRaises(SystemExit):
            build.build(GUIDE.replace("</details>", ""))

    def test_text_is_never_markup(self):
        page, _ = build.build(GUIDE.replace("Talk to coding agents", "Talk <b>to</b> `<i>` agents"))
        self.assertIn("&lt;b&gt;to&lt;/b&gt; <code>&lt;i&gt;</code>", page)


if __name__ == "__main__":
    unittest.main()
