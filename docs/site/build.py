"""Turns docs/GUIDE.md into one web page, docs/site/public/guide/index.html, that needs nothing from anywhere else.
Usage: python3 docs/site/build.py

The words are those of the guide, and what is new comes from CHANGELOG.md. This file knows how they are drawn, page.css how they look,
and page.js adds search and copy. The page in front of the guide is made by web/. A page is only written when `check` finds nothing: every
link leads somewhere, also the old ones in old-links.txt, every heading is there, and every command, key and setting of the program is in
the guide."""
import html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SOURCE = "https://github.com/R7rainz/vitals"

STEPS = {"read", "found", "opened", "changed", "wrote", "ran", "used", "failed", "proved"}
BEATS = re.compile("[\u2801-\u28ff ]+")  # dots of braille
COMMAND = re.compile(r'name: "([^"]+)".*?(?:also: \[([^\]]*)\])? \}\n')


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def esc(text):
    return html.escape(text, quote=True)


def slug(text):
    """The name GitHub gives a heading, so a link works there and here."""
    return re.sub(r"[^\w\- ]", "", text.lower()).strip().replace(" ", "-")


# Reading the guide


def blocks(text):
    """The parts of Markdown that the guide uses, as `(kind, content)`. Anything else ends the build."""
    lines, i, out = text.split("\n"), 0, []

    def take(more):
        nonlocal i
        start = i
        while i < len(lines) and more(lines[i]):
            i += 1
        return lines[start:i]

    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            i += 1
            body = take(lambda l: not l.startswith("```"))
            i += 1
            out.append(("code", (line[3:].split(), "\n".join(body))))
        elif re.match(r"#{1,3} ", line):
            i += 1
            marks, words = line.split(" ", 1)
            out.append(("h" + str(len(marks)), words.strip()))
        elif line.startswith("|"):
            rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in take(lambda l: l.startswith("|"))]
            if any(len(r) != len(rows[0]) for r in rows):
                sys.exit(f"The table at line {i} has rows of different lengths")
            out.append(("table", (rows[0], rows[2:])))
        elif line.startswith(">"):
            out.append(("quote", " ".join(l.lstrip("> ") for l in take(lambda l: l.startswith(">")))))
        elif re.match(r"(- |\d+\. )", line):
            items = []
            for l in take(lambda l: re.match(r"(- |\d+\. | +\S)", l)):
                if l.startswith(" "):
                    items[-1] += " " + l.strip()
                else:
                    items.append(l.split(" ", 1)[1])
            out.append(("ul" if line[0] == "-" else "ol", items))
        elif line.startswith("#") or line.startswith("<"):
            sys.exit(f"Line {i + 1} of the guide has something this page cannot show: {line}")
        else:
            out.append(("p", " ".join(take(lambda l: l.strip() and not re.match(r"[#|>`]|- |\d+\. ", l) or l.startswith("`") and not l.startswith("```")))))
    return out


def link(m):
    words, to = m.group(1), html.unescape(m.group(2))
    if re.match(r"https?:|#", to):
        return f'<a href="{esc(to)}">{words}</a>'
    path, _, anchor = to.partition("#")
    path = os.path.normpath(os.path.join("docs", path))
    if not os.path.isfile(os.path.join(ROOT, path)):
        sys.exit(f"The guide links to {to}, which is not there")
    if anchor and anchor not in [slug(h) for h in re.findall(r"^#+ (.+)$", read(path), re.M)]:
        sys.exit(f"The guide links to {to}, but {path} has no such heading")
    return f'<a href="{SOURCE}/blob/main/{path}{"#" + anchor if anchor else ""}">{words}</a>'


def code(text):
    dot = f'<i class="dot" style="background:{text}"></i>' if re.fullmatch(r"#[0-9A-F]{6}", text) else ""
    return f"{dot}<code>{esc(text)}</code>"


def inline(text):
    codes = []

    def keep(m):
        codes.append(m.group(1) or m.group(2))
        return f"\0{len(codes) - 1}\0"

    text = esc(re.sub(r"`` (.+?) ``|`([^`]+)`", keep, text)).replace("&quot;", '"').replace("&#x27;", "'")
    text = re.sub(r"\b((?:Ctrl|Alt|Shift)\+\w+|Esc|Enter|Tab|Space|Backspace)\b", r"<kbd>\1</kbd>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    return re.sub("\0(\\d+)\0", lambda m: code(codes[int(m.group(1))]), text)


def plain(text):
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text).replace("`", "").replace("**", "")


# Drawing


def scene(body):
    """A piece of the app in its own colours. What a row is follows from its words, as they are in the guide."""
    out = []
    for n, line in enumerate(body.split("\n")):
        cells = [(m.group(1), m.group(2)) for m in re.finditer(r"( *)(\S+(?: \S+)*)", line)]
        if not cells:
            out.append('<span class="l"> </span>')
            continue
        words = [word for _, word in cells]
        first, end, looks, kind = words[0], words[-1], [""] * len(words), ""
        if len(cells[0][0]) > 8:
            kind = "out"
            looks = [{"-": "bad", "+": "live"}.get(first, "soft")] * len(words)
        elif re.fullmatch(r"\d\d:\d\d", end):
            looks[0] = "said"
        elif end == "asks you":
            looks = ["ask"] * len(words)
        elif first in STEPS:
            looks[0] = {"failed": "bad", "proved": "live"}.get(first, "soft")
        elif first == "auto":
            kind, looks = "last", ["live"] + ["soft"] * (len(words) - 1)
        elif first == "What next?" or re.match(r"Read \d", first):
            looks = ["soft"] * len(words)
        elif n == 0 and len(first) < 20 or any(BEATS.match(word) for word in words[1:]):
            looks = ["strong"] + ["soft"] * (len(words) - 1)
        if len(words) > 1 and re.fullmatch(r"(\d+m )?\d+[smh]|\d\d:\d\d|asks you", end):
            looks[-1] = "right " + ("ask" if end == "asks you" else "soft")
        parts = []
        for (gap, word), look in zip(cells, looks):
            dots = BEATS.match(word)
            if re.fullmatch(r"\+\d+ -\d+", word):
                more, less = word.split()
                parts.append(f'<s>{gap}</s><span class="right"><span class="live">{more}</span> <span class="bad">{less}</span></span>')
            elif dots:
                parts.append(f'<s>{gap}</s><span class="beats live">{"".join(f"<i>{c}</i>" for c in dots.group(0))}</span><span class="soft">{esc(word[dots.end():])}</span>')
            else:
                parts.append(f'<s>{gap}</s><span class="{look}">{esc(word)}</span>')
        out.append(f'<span class="l {kind}">{"".join(parts)}</span>')
    return "".join(out)


class Page:
    def __init__(self, guide):
        self.ids, self.title, self.intro, self.groups, self.sections = set(), "", [], [], []
        group = ""
        for kind, content in blocks(guide):
            if kind == "h1":
                self.title = content
            elif kind == "h2":
                self.sections.append({"name": content, "id": self.new_id(slug(content)), "subs": [], "count": 0, "html": []})
            elif not self.sections:
                # The table of contents: a bold line, then the links.
                if kind == "ul":
                    self.groups.append((group, [re.search(r"#([^)]+)\)", x).group(1) for x in content]))
                elif content.startswith("**"):
                    group = plain(content)
                else:
                    self.intro.append(content)
            else:
                self.add(self.sections[-1], kind, content)
        self.news()

    def news(self):
        """The newest version that is out. The rest is a link away."""
        version, body = re.search(r"^## (\d\S*)[^\n]*\n(.*?)(?=^## |\Z)", read("CHANGELOG.md"), re.M | re.S).groups()
        self.sections.append({"name": f"What is new in {version}", "id": self.new_id("what-is-new"), "subs": [], "count": 0, "html": []})
        for kind, content in blocks(body + "\n\n[Every version](../CHANGELOG.md)"):
            self.add(self.sections[-1], kind, content)
        self.groups[-1][1].append("what-is-new")

    def new_id(self, name):
        out, n = name, 1
        while out in self.ids:
            out, n = f"{name}-{n}", n + 1
        self.ids.add(out)
        return out

    def add(self, s, kind, content):
        if kind == "h3":
            at = self.new_id(slug(content))
            s["subs"].append((at, content))
            s["html"].append(f'<h3 id="{at}"><a href="#{at}">{esc(content)}</a></h3>')
            return
        s["count"] += 1
        at = self.new_id(f'{s["id"]}-{s["count"]}')
        if kind == "p":
            drawn = f'<p id="{at}">{inline(content)}</p>'
        elif kind in ("ul", "ol"):
            drawn = f'<{kind} id="{at}">{"".join(f"<li>{inline(x)}</li>" for x in content)}</{kind}>'
        elif kind == "table":
            drawn = self.table(s, at, *content)
        elif kind == "quote":
            drawn = f'<blockquote class="copies" id="{at}"><p>{esc(content)}</p></blockquote>'
        else:
            info, body = content
            if info == ["text"]:
                drawn = f'<div class="scene" id="{at}"><pre>{scene(body)}</pre></div>'
            else:
                # A line of its own for each, so that one which wraps can hang. An option such as --version never breaks, nor does "| sh",
                # and an address breaks only after a slash.
                whole = lambda m: "<wbr>".join(f"<i>{part}</i>" for part in re.findall(r"https?://|[^/]+/?", m.group()))
                rows = "".join("<span>" + re.sub(r"(?<!\S)(?:-\S+|\| \S+|https?://\S+)", lambda m: whole(m) if m.group().startswith("http") else f"<i>{m.group()}</i>", esc(row)) + "\n</span>" for row in body.split("\n"))
                drawn = f'<div class="copies" id="{at}"><pre>{rows}</pre></div>'
        s["html"].append(drawn)

    def table(self, s, at, head, rows):
        if len(rows) == 1:
            facts = "".join(f"<div><dt>{inline(h)}</dt><dd>{inline(c)}</dd></div>" for h, c in zip(head, rows[0]))
            return f'<dl class="facts" id="{at}">{facts}</dl>'
        out = []
        for row in rows:
            # A row is found by its name: the last column of the keys, else the command or the first words.
            word = re.search(r"`(/?[^`\"\[<]+)", row[0])
            name = row[-1] if head[-1] == "Name" else (word.group(1).split()[0] if word.group(1).startswith("/") else word.group(1)) if word else row[0]
            cells = "".join(f"<td>{inline(c)}</td>" for c in row)
            out.append(f'<tr id="{self.new_id(s["id"] + "-" + slug(plain(name))[:40].strip("-"))}">{cells}</tr>')
        heads = "".join(f'<th scope="col">{inline(h)}</th>' for h in head)
        return f'<table id="{at}" class="c{len(head)} of-{slug(head[0])}"><thead><tr>{heads}</tr></thead><tbody>{"".join(out)}</tbody></table>'

    def nav(self):
        by_id, out = {s["id"]: s for s in self.sections}, []
        for name, ids in self.groups:
            rows = []
            for i in ids:
                s = by_id[i]
                subs = "".join(f'<li><a href="#{a}">{esc(t)}</a></li>' for a, t in s["subs"])
                rows.append(f'<li><a class="to" href="#{i}">{esc(s["name"])}</a>{f"<ul>{subs}</ul>" if subs else ""}</li>')
            out.append(f'<p>{esc(name)}</p><ul>{"".join(rows)}</ul>')
        return "".join(out)

    def draw(self):
        around = read("docs/site/page.html")
        fill = {
            "css": read("docs/site/page.css"), "js": read("docs/site/page.js"),
            "title": esc(self.title), "lead": inline(self.intro[0]), "about": esc(plain(self.intro[0])), "note": "".join(f"<p>{inline(p)}</p>" for p in self.intro[1:]),
            "nav": self.nav(), "moved": json.dumps(moved(self.ids | set(re.findall(r'\bid="(\w+)"', around)))),
            "source": SOURCE, "version": re.search(r'VERSION: str = "([^"]+)"', read("cli/main.blood")).group(1),
            "parts": "".join(f'<section id="{s["id"]}"><h2><a href="#{s["id"]}">{esc(s["name"])}</a></h2>{"".join(s["html"])}</section>' for s in self.sections),
        }
        return re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m.group(1)], around)


# Old links


def moved(ids):
    """Where an old link goes whose place is gone: where old-links.txt says, else to the part it was in."""
    out = {}
    for line in read("docs/site/old-links.txt").splitlines():
        name, _, to = line.partition(" ")
        if name not in ids:
            to = to or name
            while to and to not in ids:
                to = to.rpartition("-")[0]
            out[name] = to
    return out


# Checking


def check(guide, page):
    """What is wrong with the page, one line for each."""
    wrong = []
    ids = re.findall(r'\bid="([^"]+)"', page)
    wrong += [f"two parts are called {i}" for i in sorted(set(ids)) if ids.count(i) > 1]
    wrong += [f"a link leads to #{to}, which is not there" for to in sorted(set(re.findall(r'href="#([^"]*)"', page))) if to not in ids]
    wrong += [f"the old link #{name} leads nowhere, so give it a place in old-links.txt" for name, to in moved(set(ids)).items() if not to]
    wrong += [f"the page would load {x}" for x in re.findall(r'(?:\bsrc=|@import|<link[^>]+href="(?!data:)|url\((?!"?data:|\.\./fonts/))[^>\s]*', page)]
    prose = re.sub(r"^```.*?^```", "", guide, flags=re.M | re.S)
    heads = re.findall(r"^(##+) (.+)$", prose, re.M)
    contents = re.findall(r"^- \[[^\]]+\]\(#([^)]+)\)$", prose, re.M)
    wrong += [f'"{h}" is not on the page' for m, h in heads if not re.search(rf"<h{len(m)}[^>]*><a[^>]*>{re.escape(esc(h))}</a>|<section id=\"{slug(h)}\"><h2>", page)]
    wrong += [f'"{h}" is not in the list at the top of the guide' for m, h in heads if m == "##" and slug(h) not in contents]

    # The program itself says what there is.
    codes = set(re.findall(r"`` (.+?) ``|`([^`]+)`", prose))
    codes = {a or b for a, b in codes}
    first = {c.split()[0] for c in codes if c.split()}
    table = read("tui/commands.blood").partition("pub fn our_commands()")[2].partition("\n}")[0]
    for name, more in COMMAND.findall(table):
        wrong += [f"the command /{c} is not in the guide" for c in [name] + re.findall(r'"([^"]+)"', more) if f"/{c}" not in first]
    names = re.search(r"const NAMES[^=]*= \[([^\]]*)\]", read("cli/main.blood")).group(1)
    wrong += [f"vitals {c} is not in the guide" for c in re.findall(r'"([^"]+)"', names) if not any(x == f"vitals {c}" or x.startswith(f"vitals {c} ") for x in codes)]
    catalog = read("config/catalog.blood")
    for name, default in re.findall(r'^ +knob\("([^"]+)", .*"((?:[^"\\]|\\.)*)"\)$', catalog, re.M):
        row = re.search(rf"^\| `{re.escape(name)}` \|.*\| `?([^|`]*)`? \|$", prose, re.M)
        if not row:
            wrong.append(f"the setting {name} is not in the guide")
        elif default and row.group(1).strip() != default:
            wrong.append(f"the setting {name} is {default} at first, and the guide says {row.group(1).strip()}")
    for name, key in re.findall(r'^ +\("(\w+)", "(.)[^"]*", [A-Z]', catalog, re.M):
        if not re.search(rf"^\| `+ ?{re.escape(key)}[^|]*\|.*\| `{name}` \|$", prose, re.M):
            wrong.append(f"the key {key} for {name} is not in the guide")
    here = {name for name, _ in re.findall(r'^ +knob\("([^"]+)"(, )', catalog, re.M)}
    wrong += [f"the guide has a setting {s} that is gone" for s in re.findall(r"^\| `((?:notify|theme)\.\w+|\w+)` \|.*\|.*\|$", prose.partition("\n## Settings\n")[2].partition("\n## ")[0], re.M) if s not in here]
    there = {f"/{c}" for name, more in COMMAND.findall(table) for c in [name] + re.findall(r'"([^"]+)"', more)}
    wrong += [f"the guide has a command {c} that is gone" for c in re.findall(r"^\| `(/\w+)", prose, re.M) if c not in there]
    return wrong


def build(guide):
    page = Page(guide).draw()
    return page, check(guide, page)


if __name__ == "__main__":
    page, wrong = build(read("docs/GUIDE.md"))
    if wrong:
        sys.exit("The page was not written:\n" + "\n".join(f"- {w}" for w in wrong))
    os.makedirs(os.path.join(HERE, "public/guide"), exist_ok=True)
    with open(os.path.join(HERE, "public/guide/index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"docs/site/public/guide/index.html: {len(page) // 1024} kB, nothing to load from elsewhere")
