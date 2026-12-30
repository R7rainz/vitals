"""Turns docs/GUIDE.md into one web page, docs/site/index.html, that needs nothing from anywhere else.
Usage: python3 docs/site/build.py

The guide is the only place for words about Vitals. This file knows how they are drawn, page.css how they look, and page.js
adds search and copy. A page is only written when `check` finds nothing: every link leads somewhere, every heading is there,
and every command, key and setting of the program is in the guide."""
import html, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SOURCE = "https://github.com/R7rainz/vitals"

# The tags of the app and the kind of step each stands for. A result stands on the full colour.
TAGS = {"READ": "look", "FOUND": "look", "OPENED": "look", "CHANGED": "change", "WROTE": "change", "RAN": "run", "USED": "team",
        "FAILED": "bad", "PROVED": "change full"}
BARS = "▁▂▃▄▅▆▇█"
SIGNS = {"?": "ask", "●": "change", "✓": "soft", "○": "soft", "✕": "bad", "■": "soft"}
COMMAND = re.compile(r'name: "([^"]+)".*?(?:also: \[([^\]]*)\])? \}\n')
PULSE = {"b": "look", "g": "change", "v": "run", "c": "team", "r": "bad"}
# What stands in the margin beside a block, and the colour of its bar.
SIDE = {"sh": ("RUN", "run"), "lua": ("WRITE", "change"), "quote": ("SAY", "look"), "scene": ("EXAMPLE", "team"), "text": ("EXAMPLE", "team")}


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
    if text in TAGS:
        return f'<b class="tag {TAGS[text]}">{text}</b>'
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


def bars(text, colours):
    """Each bar in the colour of its letter in `PULSE`. A blank letter is the flat line, or a gap."""
    return "".join(f'<i class="{PULSE.get(c, "soft")}" style="--n:{k}">{b}</i>' for k, (b, c) in enumerate(zip(text, colours)))


def scene(info, body):
    """A piece of the app, drawn as text in the guide. What a line is follows from how it begins, as it does in the app."""
    pulses, lines = " ".join(info).partition("pulse=")[2].split(","), body.split("\n")
    out, asks, agent, columns, before = [], False, False, {}, ""

    def colours_for(places):
        letters = pulses.pop(0)
        if len(letters) != len(places):
            sys.exit(f"An example has {len(places)} bars and {len(letters)} colours")
        return dict(zip(places, letters))

    for i, line in enumerate(lines):
        cells = [(m.start(2), m.group(1), m.group(2)) for m in re.finditer(r"( *)(\S+(?: \S+)*)", line)]
        if not cells:
            asks = agent = False
            out.append('<span class="l"> </span>')
            continue
        words = [c[2] for c in cells]
        first, last, looks, kind = words[0], len(words) - 1, [""] * len(words), ""
        changed = re.match(r"( +)([+-])( {2}.*)", line)
        if changed:
            kind = "plus" if changed.group(2) == "+" else "minus"
            out.append(f'<span class="l out {kind}"><s>{changed.group(1)}</s><span>{esc(changed.group(2) + changed.group(3))}</span></span>')
            continue
        if first in SIGNS and cells[0][0] == 1:
            kind, agent, asks = "agent", True, "ASKS YOU" in words
            looks[0], looks[1], looks[last - 1], looks[last] = "sign " + SIGNS[first], "strong", "place soft", "right " + SIGNS[first]
            # Its bars stand over two rows, the lower ones on a flat line.
            columns = colours_for([k for k, c in enumerate(lines[i + 1]) if c in BARS[1:]])
        elif cells[0][0] == 1 and first != "›" and i + 1 < len(lines) and any(c in BARS[1:] for c in lines[i + 1]) and not first[0].isdigit():
            # The two rows at the top: the name, the pulse of the whole chat, and numbers under their labels.
            kind, looks = "top", ["strong"] + ["soft"] * last
            columns = colours_for([k for k, c in enumerate(lines[i + 1]) if c in BARS[1:]])
        elif before == "top" and first[0] in BARS:
            kind, looks = "top", ["change" if w.endswith("%") else "strong" for w in words]
        elif first == "›":
            kind, looks = "typing", ["change"] + ["soft"] * last
        elif before == "typing":
            kind, looks = "last", ["tag run", "tag run"] + ["soft" if k < 4 else "hint soft" for k in range(2, last + 1)]
        elif re.fullmatch(r"\d\d:\d\d", first):
            kind, looks[0] = ("work" if words[1][0] in BARS else "you"), "time"
            if kind == "work":
                columns, looks[last] = colours_for(range(cells[1][0], cells[1][0] + len(words[1]))), "right soft"
        elif first in TAGS:
            kind = "step"
            looks[last] = "right soft" if last > 1 and re.fullmatch(r"\d+s", words[last]) else "right" if re.fullmatch(r"\+\d+ -\d+", words[last]) else ""
        elif agent:
            kind, looks[0] = "agent", "doing " + ("ask" if asks else "soft")
        elif cells[0][0] > 15:
            kind = "out soft"
        parts = []
        for k, (at, gap, word) in enumerate(cells):
            if word[0] in BARS:
                drawn, looks[k] = bars(word, [columns.get(at + n, "") for n in range(len(word))]), "pulse"
            elif k == 0 and word in TAGS:
                drawn = f'<b class="tag {TAGS[word]}" style="--w:{len(word)}">{word}</b>'
            elif re.fullmatch(r"\+\d+ -\d+", word):
                more, less = word.split()
                drawn = f'<i class="change">{more}</i> <i class="bad">{less}</i>'
            else:
                drawn = re.sub(r"^(\S+)", r"<kbd>\1</kbd>", esc(word)) if looks[k].startswith("hint") else esc(word)
                if kind == "work" and 0 < k < last:
                    looks[k] = "bad" if "failed" in word else {"changed": "change", "ran": "run", "started": "team"}.get(word.split()[0], "soft")
            parts.append(f'<s>{gap}</s><span class="{looks[k]}">{drawn}</span>')
        out.append(f'<span class="l {kind}{" asks" if asks else ""}">{"".join(parts)}</span>')
        before = kind
    return "".join(out)


def height(words):
    """How high the bar of a part with so many words is, from 1 to 16, as in the two rows of the app."""
    return max(1, min(16, round(math.sqrt(words))))


class Page:
    def __init__(self, guide):
        self.ids, self.title, self.intro, self.groups, self.sections = set(), "", [], [], []
        group = ""
        for kind, content in blocks(guide):
            if kind == "h1":
                self.title = content
            elif kind == "h2":
                self.sections.append({"name": content, "id": self.new_id(slug(content)), "subs": [], "bars": [], "html": []})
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
        about = f'{s["name"]}: {s["subs"][-1][1]}' if s["subs"] else s["name"]
        at, colour, words = self.new_id(f'{s["id"]}-{len(s["bars"]) + 1}'), "soft", plain(str(content))
        if kind == "p":
            drawn = f'<p id="{at}">{inline(content)}</p>'
        elif kind in ("ul", "ol"):
            colour = "change" if kind == "ol" else "soft"
            drawn = f'<{kind} id="{at}">{"".join(f"<li>{inline(x)}</li>" for x in content)}</{kind}>'
        elif kind == "table":
            colour, drawn = "look", self.table(s, at, *content)
        else:
            if kind == "quote":
                name, drawn = "quote", f"<p>{esc(content)}</p>"
            else:
                info, body = content
                name = "scene" if "scene" in info else info[0]
                drawn = scene(info, body) if name == "scene" else esc(body)
                drawn = f'<pre{" tabindex=0" if name != "scene" else ""}>{drawn}</pre>'
                words = body
            tag, colour = SIDE[name]
            drawn = f'<div class="band {name}" id="{at}"><b class="tag side {colour}">{tag}</b>{drawn}</div>'
        s["html"].append(drawn)
        s["bars"].append((at, about, colour, height(len(words.split()))))

    def table(self, s, at, head, rows):
        if len(rows) == 1:
            facts = "".join(f"<div><dt>{inline(h)}</dt><dd>{self.number(c)}</dd></div>" for h, c in zip(head, rows[0]))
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

    def number(self, text):
        n, _, unit = text.partition(" ")
        return f'{esc(n)}<small>{" " + esc(unit) if unit else ""}</small>'

    def nav(self):
        by_id, out = {s["id"]: s for s in self.sections}, []
        for name, ids in self.groups:
            rows = []
            for i in ids:
                s = by_id[i]
                small = "".join(f'<i class="{c}" style="--h:{h}"></i>' for _, _, c, h in s["bars"])
                subs = "".join(f'<li><a href="#{a}">{esc(t)}</a></li>' for a, t in s["subs"])
                rows.append(f'<li><a class="to" href="#{i}">{esc(s["name"])}<span class="bars" aria-hidden="true">{small}</span></a>{f"<ul>{subs}</ul>" if subs else ""}</li>')
            out.append(f'<p>{esc(name)}</p><ul>{"".join(rows)}</ul>')
        return "".join(out)

    def draw(self):
        count = lambda *ids: str(sum(len(re.findall(r"<tr id=", "".join(s["html"]))) for s in self.sections if s["id"] in ids))
        words = len(re.sub(r"<[^>]+>", " ", "".join("".join(s["html"]) for s in self.sections)).split())
        facts = [("Commands", count("commands-in-a-chat", "commands-in-the-terminal"), "", "#commands-in-a-chat", "run"),
                 ("Keys", count("keys"), "", "#keys", "look"), ("Settings", count("settings"), "", "#settings", "look"),
                 ("To read", str(round(words / 230)), " min", "#start", "soft")]
        big = "".join(f'<a href="#{a}" tabindex="-1" data-t="{esc(t)}" class="{c}{" first" if a == s["bars"][0][0] and s is not self.sections[0] else ""}" style="--h:{h}"></a>' for s in self.sections for a, t, c, h in s["bars"])
        fill = {
            "css": read("docs/site/page.css"), "js": read("docs/site/page.js"),
            "title": esc(self.title), "lead": inline(self.intro[0]), "about": esc(plain(self.intro[0])), "note": "".join(f"<p>{inline(p)}</p>" for p in self.intro[1:]),
            "numbers": "".join(f'<a href="{to}"><dt>{n}</dt><dd class="{c}">{v}<small>{u}</small></dd></a>' for n, v, u, to, c in facts),
            "pulse": big, "nav": self.nav(), "source": SOURCE, "version": re.search(r'VERSION: str = "([^"]+)"', read("cli/main.blood")).group(1),
            "parts": "".join(f'<section id="{s["id"]}"><h2><a href="#{s["id"]}">{esc(s["name"])}</a></h2>{"".join(s["html"])}</section>' for s in self.sections),
        }
        return re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m.group(1)], read("docs/site/page.html"))


# Checking


def check(guide, page):
    """What is wrong with the page, one line for each."""
    wrong = []
    ids = re.findall(r'\bid="([^"]+)"', page)
    wrong += [f"two parts are called {i}" for i in sorted(set(ids)) if ids.count(i) > 1]
    wrong += [f"a link leads to #{to}, which is not there" for to in sorted(set(re.findall(r'href="#([^"]*)"', page))) if to not in ids]
    wrong += [f"the page would load {x}" for x in re.findall(r'(?:\bsrc=|@import|<link[^>]+href="(?!data:)|url\((?!data:))[^>\s]*', page)]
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
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"docs/site/index.html: {len(page) // 1024} kB, nothing to load from elsewhere")
