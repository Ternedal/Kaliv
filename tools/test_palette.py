"""kaliv.dk draws with Kaliv's colour roles and with nothing else.

The role values are ModelRig's (assets/design/kaliv-ui-guide/kaliv-ui-tokens.json,
schema 2.0): the dark theme for the whole site, and the gold family for the
primary action. That is ModelRig DDR-002, B1 (gold on warm black is the
identity, and the ground is the token file's warm black on every surface; blue
is kept for what is running, and this site shows nothing that is) and B2
step 1 (a sister repository copies the values and holds them with a test).
Anders decided on 13/12-2026 that the site is warm black throughout, not light
with dark bands. The one light role is the ink a page is printed with.

This file reads the stylesheet, the templates and the scripts as text. The
reader between the two markers below is the one BodyRig and VoiceRig use, word
for word; it is the test's own and not a browser's, and a way of writing CSS
that it reads wrongly is corrected there, in one place. What it cannot see is
written next to the script reader.

Reading text has a limit that matters here. A rule says what it says; whether
it takes effect depends on where it stands and on every other rule. So the
stylesheet is held to a plain shape (rules at the top level, or directly
inside @media, and nothing nested), and the few rules that carry a claim are
held to exact lists. The claims themselves, that a focus ring can be seen,
that the page is dark, that print is dark ink on paper, are checked where they
take effect: tools/check-palette.mjs asks Chrome, as part of the site checks.

The site's Content-Security-Policy refuses inline styles, and
tools/check-site.mjs checks that it is enforced, so site.css is the only
stylesheet a page can have.
"""
from __future__ import annotations

import json
import re
import unittest
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
STYLESHEET = ROOT / "site.css"

# The roles, as site.css has to declare them: once, in the first rule, with
# these values, under the names ModelRig's generator gives them.
KALIV_ROLES = {
    "--kaliv-dark-canvas": "#0B0A09",
    "--kaliv-dark-surface": "#171411",
    "--kaliv-dark-elevated": "#211B16",
    "--kaliv-dark-surface-dim": "#14110E",
    "--kaliv-dark-border": "#2A2521",
    "--kaliv-dark-text": "#F3EFE6",
    "--kaliv-dark-text-soft": "#E9DFCA",
    "--kaliv-dark-muted": "#A89D90",
    "--kaliv-dark-faint": "#8A8073",
    "--kaliv-dark-caps": "#857A6C",
    "--kaliv-dark-accent": "#D4AB52",
    "--kaliv-dark-ok": "#77836D",
    "--kaliv-dark-scrim": "#050403A3",
    "--kaliv-gold-fill": "#B08A3E",
    "--kaliv-gold-on": "#2B1C05",
    "--kaliv-gold-tint": "#D4AB5229",
    "--kaliv-light-text": "#231E19",
}
# The ink for print. On a screen nothing may use it.
PRINT_INK = "--kaliv-light-text"
# The site's own names for where a role is used, with every place one of them
# is declared and the role it points at there. This is the whole list: each
# name once, in a :root rule at the top level. A name declared in any other
# rule, a second time, or pointing at another role is refused: re-pointing a
# name moves every rule that uses it, without a colour being written anywhere.
ALIAS_DECLARATIONS = {
    (":root", "--ink"): "--kaliv-dark-text",
    (":root", "--muted"): "--kaliv-dark-muted",
    (":root", "--paper"): "--kaliv-dark-canvas",
    (":root", "--line"): "--kaliv-dark-border",
    (":root", "--accent"): "--kaliv-dark-accent",
    (":root", "--focus"): "--kaliv-dark-accent",
    (":root", "--dark"): "--kaliv-dark-canvas",
}
ALIASES = {name for _, name in ALIAS_DECLARATIONS}
# Not a colour: the monospace font list. Declared once.
OTHER_DECLARATIONS = {(":root", "--mono"): "ui-monospace,Consolas,monospace"}
OTHER_PROPERTIES = {name for _, name in OTHER_DECLARATIONS}
# The at-rules the stylesheet uses. @import brings in another stylesheet,
# @property can give a name a value no rule declares, and @layer and @supports
# change which declaration wins; none of them is used, so none is allowed.
AT_RULES = {"media"}
# Every rule that says how focus looks, in the order they stand, each at the
# top level. No other rule may declare an outline, or `all`, which resets one.
FOCUS_RULES = [
    ("main:focus", [("outline", "none")]),
    (
        'a:focus-visible,summary:focus-visible,button:focus-visible,[tabindex="0"]:focus-visible',
        [("outline", "3px solid var(--focus)"), ("outline-offset", "5px")],
    ),
    (".skip-link:focus", [("transform", "translateY(0)")]),
    (":where(.page-404) a:focus-visible", [("outline", "2px solid var(--kaliv-dark-text)"), ("outline-offset", "4px")]),
    (
        ":where(.page-offline) button:focus-visible",
        [("outline", "2px solid var(--kaliv-dark-text)"), ("outline-offset", "4px")],
    ),
]
# What print does to every element: dark ink, no backgrounds.
PRINT_EVERYTHING = [("color", f"var({PRINT_INK}) !important"), ("background", "transparent !important")]
# Every `!important` in the stylesheet, in the order they stand: the print rule,
# and one that stops smooth scrolling. No other rule may use it, so no rule can
# be set above the print rule.
IMPORTANT = [
    (("@media print",), "*", "color"),
    (("@media print",), "*", "background"),
    (("@media (prefers-reduced-motion: reduce)",), "*:where(:where(.page-404), :where(.page-404) *)", "scroll-behavior"),
]
# The browser's own page colour, where a page says it in markup or in the manifest.
THEME_COLOUR = KALIV_ROLES["--kaliv-dark-canvas"]


# --- CSS reading for the colour contract -------------------------------------
# The same helpers are used, word for word, by BodyRig's and VoiceRig's UI
# contract tests. They read CSS the way a browser would for this purpose:
# strings and url(…) are kept whole, a comment outside them is a space,
# at-rules that group rules are entered, and a rule is a selector with a list
# of declarations.

CSS_NAMED_COLOURS = frozenset("""
aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown
burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan
darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid
darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet
deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro
ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki
lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow
lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray
lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine
mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise
mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab
orange orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru
pink plum powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown
seagreen seashell sienna silver skyblue slateblue slategray slategrey snow springgreen steelblue tan
teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen
""".split())
# System colours and the other ways CSS can name a colour without a literal.
CSS_SYSTEM_COLOURS = frozenset("""
accentcolor accentcolortext activetext buttonborder buttonface buttontext canvas canvastext field
fieldtext graytext highlight highlighttext linktext mark marktext selecteditem selecteditemtext
visitedtext
""".split())
COLOUR_FUNCTIONS_REFUSED = frozenset(
    "hsl hsla hwb lab lch oklab oklch color color-mix device-cmyk light-dark contrast-color".split()
)


UNQUOTED_URL = re.compile(r"url\(\s*(?![\"'\s])", flags=re.IGNORECASE)
# What CSS counts as whitespace: space, tab, line feed, carriage return, form
# feed. Python's isspace(), strip() and split() count more (a no-break space,
# an em space, a vertical tab, a line separator). To a browser those are part
# of the name they stand next to.
CSS_WHITESPACE = " \t\n\r\f"


def css_read(css: str) -> tuple[str, str]:
    """(the CSS with every comment made a space, the same with the inside of strings and url(…) blanked).

    This is how a browser divides the text, as far as the contract needs it.
    A comment is not a comment inside a quoted string or an unquoted url(…),
    so a rule cannot be hidden between two strings that hold /* and */. A
    comment elsewhere separates what stands on either side of it, so it
    becomes a space and not nothing. And a backslash can spell any name
    (\\6d agenta is magenta, --\\62 g is --bg), so outside a quoted string it
    is refused, as is a string or a comment that is never closed, and a
    character that Python takes for whitespace and CSS does not.
    """
    clean: list[str] = []
    shape: list[str] = []
    position = 0
    while position < len(css):
        char = css[position]
        unquoted_url = char in "uU" and UNQUOTED_URL.match(css, position)
        if char in "\"'":
            end = position + 1
            while end < len(css) and css[end] != char:
                if css[end] == "\n":
                    raise ValueError(f"a string is not closed on its line: {css[position:position + 40]!r}")
                end += 2 if css[end] == "\\" else 1
            if end >= len(css):
                raise ValueError(f"a string is never closed: {css[position:position + 40]!r}")
            clean.append(css[position:end + 1])
            shape.append(char + "\0" * (end - position - 1) + char)
            position = end + 1
        elif unquoted_url and (position == 0 or not re.match(r"[\w-]", css[position - 1])):
            end = css.find(")", position)
            if end == -1 or "\\" in css[position:end]:
                raise ValueError(f"a url(…) that cannot be read: {css[position:position + 40]!r}")
            clean.append(css[position:end + 1])
            shape.append("url(" + "\0" * (end - position - 4) + ")")
            position = end + 1
        elif css.startswith("/*", position):
            end = css.find("*/", position + 2)
            if end == -1:
                raise ValueError(f"a comment is never closed: {css[position:position + 40]!r}")
            clean.append(" " * (end + 2 - position))
            shape.append(" " * (end + 2 - position))
            position = end + 2
        elif char == "\\":
            raise ValueError(f"a backslash outside a quoted string: {css[max(0, position - 20):position + 20]!r}")
        elif char.isspace() and char not in CSS_WHITESPACE:
            raise ValueError(f"whitespace that CSS does not count as whitespace: {css[max(0, position - 20):position + 20]!r}")
        else:
            clean.append(char)
            shape.append(char)
            position += 1
    return "".join(clean), "".join(shape)


def _declarations(clean: str, shape: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    start = 0
    depth = 0
    for position in range(len(shape) + 1):
        char = shape[position] if position < len(shape) else ";"
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        if (char == ";" and depth == 0) or position == len(shape):
            colon = shape.find(":", start, position)
            name = clean[start:colon].strip() if colon != -1 else ""
            if name:
                value = " ".join(clean[colon + 1:position].split())
                found.append((name if name.startswith("--") else name.lower(), value))
            start = position + 1
    return found


def css_declarations(body: str) -> list[tuple[str, str]]:
    """`a: b; c: d` as [(a, b), (c, d)]; a semicolon or a colon inside a string or inside brackets divides nothing."""
    return _declarations(*css_read(body))


def css_rules(css: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """Every block in source order as (prelude, its own declarations).

    A block may hold declarations and other blocks side by side: a nested
    rule (`.a { color: x; & span { … } }`), a conditional inside a rule, or a
    margin box inside @page. A browser applies both, so both are read: the
    block's own declarations, wherever they stand between the blocks it
    holds, and then each of those blocks the same way. A block that only
    groups others, like @media at the top level, has none of its own and is
    not listed.
    """
    clean, shape = css_read(css)
    rules: list[tuple[str, list[tuple[str, str]]]] = []

    def walk(start: int, stop: int, prelude: str | None) -> None:
        listed_at = len(rules)
        own_clean: list[str] = []
        own_shape: list[str] = []
        item = start  # where the declaration, or the prelude of the next block, begins
        cursor = start
        holds_blocks = False
        while cursor < stop:
            if shape[cursor] == ";":
                own_clean.append(clean[item:cursor + 1])
                own_shape.append(shape[item:cursor + 1])
                item = cursor + 1
            elif shape[cursor] == "{":
                depth = 1
                end = cursor + 1
                while end < stop and depth:
                    depth += {"{": 1, "}": -1}.get(shape[end], 0)
                    end += 1
                walk(cursor + 1, end - 1 if depth == 0 else stop, " ".join(clean[item:cursor].split()))
                holds_blocks = True
                item = cursor = end
                continue
            cursor += 1
        own_clean.append(clean[item:stop])
        own_shape.append(shape[item:stop])
        declarations = _declarations("".join(own_clean), "".join(own_shape))
        if prelude is not None and (declarations or not holds_blocks):
            rules.insert(listed_at, (prelude, declarations))

    walk(0, len(shape), None)
    return rules


def colours_in(value: str) -> tuple[list[str], list[str]]:
    """(RRGGBB of every colour literal in a CSS value, everything that names a colour another way)."""
    value = re.sub(r"url\([^)]*\)", " ", value)
    value = re.sub(r"\"[^\"]*\"|'[^']*'", " ", value)
    value = re.sub(r"var\(\s*--[A-Za-z0-9_-]+\s*", "var(", value)
    literals: list[str] = []
    refused: list[str] = []
    if "\\" in value:
        refused.append("a backslash, which can spell any colour")
    for match in re.finditer(r"#([0-9A-Fa-f]+)\b", value):
        digits = match.group(1)
        if len(digits) in (3, 4):
            literals.append("".join(char * 2 for char in digits[:3]).upper())
        elif len(digits) in (6, 8):
            literals.append(digits[:6].upper())
        else:
            refused.append(match.group(0))
    for match in re.finditer(r"(?<![\w-])([A-Za-z][A-Za-z0-9-]*)\(", value):
        name = match.group(1).lower()
        if name not in ("rgb", "rgba") and name not in COLOUR_FUNCTIONS_REFUSED:
            continue
        depth = 1
        cursor = match.end()
        while cursor < len(value) and depth:
            depth += {"(": 1, ")": -1}.get(value[cursor], 0)
            cursor += 1
        call = value[match.start():cursor]
        channels = re.fullmatch(
            r"rgba?\(\s*(\d{1,3})\s*[, ]\s*(\d{1,3})\s*[, ]\s*(\d{1,3})\s*(?:[,/]\s*[\d.]+%?\s*)?\)", call, flags=re.IGNORECASE
        )
        if name in ("rgb", "rgba") and channels and all(int(part) <= 255 for part in channels.groups()):
            literals.append("%02X%02X%02X" % tuple(int(part) for part in channels.groups()))
        else:
            refused.append(call)
    words = re.sub(r"[A-Za-z][A-Za-z0-9-]*\(", " (", value)
    for word in re.findall(r"(?<![\w#.-])[A-Za-z][A-Za-z-]*(?![\w(-])", words):
        if word.lower() in CSS_NAMED_COLOURS or word.lower() in CSS_SYSTEM_COLOURS:
            refused.append(word)
    return literals, refused
# --- markup reading -------------------------------------------------------------
# A page is read twice. Once by an HTML parser, which knows what a tag and an
# attribute are: a ">" inside a quoted value does not end the tag, a name may
# be written in any case, and &#x6d; is an m. And once as plain text, with
# patterns that follow how a browser reads it, which is also how markup that a
# script builds is read. What either reader finds is held to the contract, and
# a page the two readers do not divide the same way is refused.

COLOUR_ATTRIBUTES = ("fill", "stroke", "stop-color", "flood-color", "lighting-color", "color", "bgcolor")
PRESENTATION_ATTRIBUTES = ("style",) + COLOUR_ATTRIBUTES
BODY_COLOUR_ATTRIBUTES = ("text", "link", "vlink", "alink")


class PageReader(HTMLParser):
    """Start tags with their attributes, and the text of <style> and <script> elements."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, list[tuple[str, str]]]] = []
        self.raw: dict[str, list[str]] = {"style": [], "script": []}
        self._inside = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, [(name, value or "") for name, value in attrs]))
        if tag in self.raw:
            self.raw[tag].append("")
            self._inside = tag

    def handle_endtag(self, tag: str) -> None:
        if tag == self._inside:
            self._inside = ""

    def handle_data(self, data: str) -> None:
        if self._inside:
            self.raw[self._inside][-1] += data


def read_page(text: str) -> PageReader:
    page = PageReader()
    page.feed(text)
    page.close()
    return page


def raw_text_elements(text: str, tag: str) -> list[str]:
    """The contents of every <style> or <script> element in a text, read as text."""
    pattern = rf"<{tag}\b[^>]*>(.*?)(?:</{tag}(?=[\t\n\f\r />])[^>]*>|\Z)"
    return [match.group(1) for match in re.finditer(pattern, text, flags=re.DOTALL | re.IGNORECASE)]


def attribute_values(text: str, names: tuple[str, ...] | str) -> list[tuple[str, str, bool]]:
    """(name, value, quoted) wherever a text sets one of the attributes: name="…", name='…' or name=….

    `names` is a tuple of attribute names, or a pattern for them. Names are
    matched in any case. Values are as written; the caller decodes entities.
    """
    which = names if isinstance(names, str) else "|".join(re.escape(name) for name in names)
    pattern = rf"""(?<![\w$-])({which})\s*=\s*(?:\\?(["'])(.*?)\\?\2|([^\s"'`=<>\\]+))"""
    return [
        (match.group(1).lower(), match.group(3) if match.group(2) else match.group(4), bool(match.group(2)))
        for match in re.finditer(pattern, text, flags=re.DOTALL | re.IGNORECASE)
    ]


def page_problems(text: str) -> list[str]:
    """What makes a page read differently to the two readers, or end a script where it does not seem to."""
    problems: list[str] = []
    parsed = read_page(text)
    for tag in ("script", "style"):
        as_text = len(re.findall(rf"<{tag}\b", text, flags=re.IGNORECASE))
        if as_text != len(parsed.raw[tag]):
            problems.append(f"{as_text} <{tag}> start tags in the text, {len(parsed.raw[tag])} elements to the parser")
    if any("<!--" in block for block in raw_text_elements(text, "script") + parsed.raw["script"]):
        problems.append("a <script> holds '<!--', after which it need not end at the next </script>")
    return problems


def markup_css_sources(
    name: str, text: str, page: bool = False
) -> list[tuple[str, list[tuple[str, list[tuple[str, str]]]]]]:
    """The CSS in a page, or in markup a script builds: <style> elements, style attributes, colour attributes.

    Attribute values are read as written and with their entities decoded.
    With `page`, the parser's reading is added, and with it the attributes
    that only mean a colour on one element: <body text link vlink alink> and
    <meta name="theme-color" content>.
    """
    sources = [(f"{name} <style>", css_rules(block)) for block in raw_text_elements(text, "style")]
    inline: list[tuple[str, list[tuple[str, str]]]] = []
    for _, value, _ in attribute_values(text, ("style",)):
        inline += [("style attribute", css_declarations(reading)) for reading in sorted({value, unescape(value)})]
    for attribute, value, _ in attribute_values(text, COLOUR_ATTRIBUTES):
        inline += [(f"{attribute} attribute", [(attribute, reading)]) for reading in sorted({value, unescape(value)})]
    if page:
        parsed = read_page(text)
        sources += [(f"{name} <style>, parsed", css_rules(block)) for block in parsed.raw["style"]]
        for tag, attributes in parsed.tags:
            names_a_colour = tag == "meta" and any(key == "name" and "color" in value.lower() for key, value in attributes)
            for attribute, value in attributes:
                if attribute == "style":
                    inline.append(("style attribute, parsed", css_declarations(value)))
                elif attribute in COLOUR_ATTRIBUTES or (tag == "body" and attribute in BODY_COLOUR_ATTRIBUTES):
                    inline.append((f"{attribute} attribute, parsed", [(attribute, value)]))
                elif names_a_colour and attribute == "content":
                    inline.append(("meta content, parsed", [("content", value)]))
    if inline:
        sources.append((f"{name} attributes", inline))
    return sources


# --- script reading for the colour contract ------------------------------------
# A script may move, size and show things. The colour of a state belongs to a
# class in a stylesheet. So what a script may do to presentation is a closed
# list, and everything else is refused. This is a restriction on how scripts
# are written, read from their text; it is not an analysis of what they do when
# they run. Comments and strings are read like code, on purpose: in doubt, red.
#
# What a reading of the text cannot see: a name that is put together when the
# script runs (element["st" + "yle"], a string escape, a name that comes from
# data), and code that is fetched and run from somewhere else. The contract is
# there to stop a second palette arriving by habit, not to stop someone who
# sets out to defeat it.

REFUSED_NAMES = (
    # stylesheets made or changed from script
    "insertRule", "replaceSync", "adoptedStyleSheets", "CSSStyleSheet", "attributeStyleMap", "styleSheets",
    "cssText", "cssRules", "setProperty", "registerProperty", "addModule",
    # colour without CSS: rich-text commands, drawing on a canvas, and what <body> had before CSS
    "execCommand", "getContext", "fillStyle", "strokeStyle", "vLink", "aLink",
)
REFUSED_PATTERNS = (
    (r"(?<![\w$.])eval\s*\(", "eval runs text as code"),
    (r"\bnew\s+Function\b", "new Function runs text as code"),
    (r"\bdocument\s*\.\s*write(?:ln)?\s*\(", "document.write puts markup on the page that is not read"),
    (r"\.\s*animate\s*\(", ".animate() can set any property"),
    (r"""\bset(?:Timeout|Interval)\s*\(\s*["'`]""", "a timer is given code as text"),
    (r"(?<![\w$.])with\s*\(", "`with` reaches an element's style without naming the element"),
    (r"""createElement(?:NS)?\s*\([^()]*["'`](?i:link|script|base|meta|canvas)["'`]\s*\)""",
     "a script creates an element that loads, redirects or draws"),
    (r"""["'`]\s*(?i:stylesheet)\s*["'`]""", "a script names a stylesheet to load"),
    (r"\bbody\s*\.\s*(?:text|link|background)\s*=(?!=)", "the old colour properties of <body>"),
    (r"""setAttribute(?:NS)?\s*\([^()]*["'`](?i:text|link|vlink|alink|background)["'`]\s*,""",
     "the old colour attributes of <body>"),
    (r"(?i:colou?r)", "a script says colour; the colour of a state belongs to a class in a stylesheet"),
    (r"<!--", "an HTML comment opener in a script"),
)


def script_sources(folder: Path) -> list[tuple[str, str]]:
    """Every piece of script in a UI folder.

    .js files; and in pages, as both readers find them, <script> elements,
    on*= handlers and javascript: addresses.
    """
    found: list[tuple[str, str]] = []
    for path in sorted(folder.iterdir()):
        if path.suffix == ".js":
            found.append((path.name, path.read_text(encoding="utf-8")))
        elif path.suffix == ".html":
            text = path.read_text(encoding="utf-8")
            parsed = read_page(text)
            for number, block in enumerate(raw_text_elements(text, "script") + parsed.raw["script"], 1):
                if block.strip():
                    found.append((f"{path.name} <script> {number}", block))
            for handler, value, _ in attribute_values(text, r"on[a-z]+"):
                found.append((f"{path.name} {handler}=", unescape(value)))
            for tag, attributes in parsed.tags:
                for attribute, value in attributes:
                    address = re.sub(r"[\t\n\r]", "", value).strip().lower()
                    if attribute.startswith("on") or address.startswith("javascript:"):
                        found.append((f"{path.name} <{tag} {attribute}>", value))
    return found


def injected_stylesheets(script: str) -> tuple[list[str], list[str]]:
    """(the CSS of every <style> element a script creates, what stops one of them being read).

    One shape can be read: `const x = ….createElement("style")`, then at most
    `x.id = …`, exactly one `x.textContent = `…`;` from a template with nothing
    interpolated, and `….appendChild(x)`. Any other use of the element is
    something this file cannot follow, and is reported.
    """
    css: list[str] = []
    unreadable: list[str] = []
    creations = re.findall(r"""createElement\(\s*(["'`])style\1\s*\)""", script)
    bound = re.findall(
        r"""(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*[\w$.?]*createElement\(\s*(["'`])style\2\s*\)""", script
    )
    if len(bound) != len(creations):
        unreadable.append("a <style> element is created without being bound to a name of its own")
    for name, _ in bound:
        templates: list[str] = []
        for use in re.finditer(rf"""(?<![\w$.\"'`-]){re.escape(name)}(?![\w$\"'`-])""", script):
            before = script[max(0, use.start() - 24):use.start()]
            after = script[use.end():]
            template = re.match(r"\s*\.\s*textContent\s*=\s*`([^`]*)`\s*;", after)
            if template:
                templates.append(template.group(1))
            elif re.search(r"(?:const|let|var)\s+$", before) and re.match(r"\s*=\s*[\w$.?]*createElement\(", after):
                continue
            elif re.match(r"\s*\.\s*id\s*=(?!=)", after):
                continue
            elif re.search(r"appendChild\(\s*$", before) and re.match(r"\s*\)", after):
                continue
            elif re.match(r"""\s*=\s*\\?["']""", after):
                continue  # style="…" in markup, which is read as CSS where the markup is read
            else:
                unreadable.append(f"the <style> element `{name}` is used in a way that cannot be followed: {after[:40]!r}")
        if len(templates) != 1:
            unreadable.append(f"the <style> element `{name}` is filled {len(templates)} times from a fixed template, not once")
        elif "${" in templates[0]:
            unreadable.append(f"the <style> element `{name}` is filled from a template with something interpolated")
        else:
            css.append(templates[0])
    return css, unreadable


def script_offences(script: str, allowed_style_properties: frozenset[str]) -> list[str]:
    """Every way a script reaches presentation outside the closed list."""
    offences: list[str] = []

    # 1. The style object: `.style.<a property on the list>` and nothing else.
    #    Not .style[…], not .style = …, not handing the object on, not a method,
    #    and not taken out of the element by destructuring.
    for match in re.finditer(r"(?:\?\.|\.)\s*style(?![\w$-])", script):
        after = script[match.end():match.end() + 60]
        member = re.match(r"\s*(?:\?\.|\.)\s*([A-Za-z_$][\w$]*)", after)
        if not member:
            offences.append(f"the style object is used some other way than .style.<property>: .style{after[:28]!r}")
        elif member.group(1) not in allowed_style_properties:
            offences.append(f".style.{member.group(1)} is not a property a script may touch")
    for group in re.finditer(r"(?<!\$)\{([^{}]*)\}", script):
        if any(re.fullmatch(r"\s*style\s*(?:=(?!=).*)?", part, flags=re.DOTALL) for part in group.group(1).split(",")):
            offences.append(f"`style` is taken out of an object by name: {group.group(0)[:40]!r}")

    # 2. The names of attributes that carry style or colour, in any case, as a
    #    string or as a key: setAttribute("STYLE", …), element["style"],
    #    {fill: …}, el("style").
    injected, unreadable = injected_stylesheets(script)
    offences += unreadable
    literals = re.findall(
        r"""(["'`])(""" + "|".join(PRESENTATION_ATTRIBUTES) + r""")\1""", script, flags=re.IGNORECASE
    )
    for _, word in literals:
        if word != "style":
            offences.append(f'the attribute name "{word}" appears as a string')
    if sum(1 for _, word in literals if word == "style") > len(injected):
        offences.append('"style" appears as a string outside a <style> element that is read as CSS')
    code = script
    for css in injected + raw_text_elements(script, "style"):
        code = code.replace(css, " ")
    for _, value, quoted in attribute_values(code, ("style",)):
        if quoted:
            code = code.replace(value, " ")
    for match in re.finditer(r"(?<![\w$.-])(style|fill|stroke|color|bgcolor)\s*:(?!:)", code, flags=re.IGNORECASE):
        offences.append(f"`{match.group(1)}:` is a key or a label named like an attribute that carries style or colour")

    # 3. Other ways to a colour, a stylesheet or unread code.
    for name in REFUSED_NAMES:
        if re.search(rf"(?<![\w$]){re.escape(name)}(?![\w$])", script):
            offences.append(f"{name} is not something a script here may use")
    for pattern, why in REFUSED_PATTERNS:
        found = re.search(pattern, script)
        if found:
            offences.append(f"{why}: {found.group(0)[:40]!r}")

    # 4. Markup a script builds is read as CSS, so its style and colour
    #    attributes have to be fixed text: nothing interpolated, nothing joined,
    #    whether the value is quoted in the markup or not.
    for name, value, quoted in attribute_values(script, PRESENTATION_ATTRIBUTES):
        joined = quoted and re.search(r"""["'`]\s*\+|\+\s*["'`]|^\s*\+|\+\s*$""", value)
        if "${" in value or joined:
            offences.append(f"{name}=… in markup is put together at run time: {value[:40]!r}")
    return offences


def loaded_from_elsewhere(folder: Path, mount: str) -> list[str]:
    """Stylesheets, scripts and pages that are used without being files in this folder.

    The contract reads the files in the folder. What comes from anywhere else
    is not read, so it may not be loaded. Pages are read by both readers.
    """
    def local(reference: str) -> bool:
        return reference.startswith(mount) and "/" not in reference[len(mount):] and (folder / reference[len(mount):]).is_file()

    found: list[str] = []
    for path in sorted(folder.iterdir()):
        if path.suffix not in {".html", ".css", ".js"}:
            continue
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".html":
            for tag in re.findall(r"<script\b[^>]*>", text, flags=re.IGNORECASE):
                sources = [value for _, value, _ in attribute_values(tag, ("src",))]
                if re.search(r"(?<![\w-])src\b", tag, flags=re.IGNORECASE) and not (sources and all(map(local, sources))):
                    found.append(f"{path.name}: {tag}")
            for tag in re.findall(r"<link\b[^>]*>", text, flags=re.IGNORECASE):
                targets = [value for _, value, _ in attribute_values(tag, ("href",))]
                styles = re.search(r"""stylesheet|(?<![\w-])as\s*=\s*["']?style""", tag, flags=re.IGNORECASE)
                if styles and not (targets and all(map(local, targets))):
                    found.append(f"{path.name}: {tag}")
            for tag, attributes in read_page(text).tags:
                values = dict(reversed(attributes))
                styles = "stylesheet" in values.get("rel", "").lower() or values.get("as", "").lower() == "style"
                if tag == "script" and "src" in values and not local(values["src"]):
                    found.append(f"{path.name}: <script src={values['src']!r}>, as parsed")
                if tag == "link" and styles and not local(values.get("href", "")):
                    found.append(f"{path.name}: <link href={values.get('href', '')!r}>, as parsed")
                if tag == "base":
                    found.append(f"{path.name}: <base> moves every address on the page")
                if "srcdoc" in values:
                    found.append(f"{path.name}: srcdoc holds a page that is not read")
            if re.search(r"<base\b", text, flags=re.IGNORECASE):
                found.append(f"{path.name}: <base> moves every address on the page")
        if path.suffix in {".html", ".js"} and re.search(r"(?<![\w$-])srcdoc\b", text, flags=re.IGNORECASE):
            found.append(f"{path.name}: srcdoc holds a page that is not read")
        if re.search(r"@import\b", css_read(text)[0] if path.suffix == ".css" else text, flags=re.IGNORECASE):
            found.append(f"{path.name}: @import")
        if path.suffix in {".html", ".js"}:
            for match in re.finditer(r"(?<![\w$.])import\s*\(([^)]*)\)", text):
                literal = re.fullmatch(r"""\s*(["'])(.*?)\1\s*""", match.group(1))
                if not (literal and local(literal.group(2))):
                    found.append(f"{path.name}: import({match.group(1).strip()[:50]})")
            for match in re.finditer(r"""(?m)^\s*import\s+(?:[^"'`;]*?\sfrom\s+)?(["'])(.*?)\1""", text):
                if not local(match.group(2)):
                    found.append(f"{path.name}: import from {match.group(2)!r}")
            if re.search(r"\bimportScripts\s*\(|\bnew\s+(?:Shared)?Worker\b", text):
                found.append(f"{path.name}: a worker loads script of its own")
    return found
# --- end of the shared helpers ------------------------------------------------


Block = tuple[tuple[str, ...], str, list[tuple[str, str]], bool]


def _read() -> tuple[str, str]:
    return css_read(STYLESHEET.read_text(encoding="utf-8"))


def _blocks() -> tuple[list[Block], str]:
    """(every block of the stylesheet with where it stands, the text that stands in no block).

    A block is (the blocks around it, its own prelude, its own declarations,
    whether it is closed). css_rules gives the same rules flattened; this keeps
    what flattening loses, which is where a rule stands.
    """
    clean, shape = _read()
    found: list[Block | None] = []

    def walk(start: int, stop: int, around: tuple[str, ...]) -> tuple[list[tuple[str, str]], str]:
        own_clean: list[str] = []
        own_shape: list[str] = []
        cursor = item = start
        while cursor < stop:
            if shape[cursor] == ";":
                own_clean.append(clean[item:cursor + 1])
                own_shape.append(shape[item:cursor + 1])
                item = cursor + 1
            elif shape[cursor] == "{":
                depth, end = 1, cursor + 1
                while end < stop and depth:
                    depth += {"{": 1, "}": -1}.get(shape[end], 0)
                    end += 1
                prelude = " ".join(clean[item:cursor].split())
                index = len(found)
                found.append(None)
                declarations, _ = walk(cursor + 1, end - 1 if depth == 0 else stop, around + (prelude,))
                found[index] = (around, prelude, declarations, depth == 0)
                item = cursor = end
                continue
            cursor += 1
        own_clean.append(clean[item:stop])
        own_shape.append(shape[item:stop])
        return _declarations("".join(own_clean), "".join(own_shape)), "".join(own_clean)

    _, loose = walk(0, len(shape), ())
    return [block for block in found if block is not None], loose


def _top() -> list[tuple[str, list[tuple[str, str]]]]:
    """The rules at the top level, which are the ones that apply whatever the screen."""
    return [
        (prelude, declarations) for around, prelude, declarations, _ in _blocks()[0] if not around and not prelude.startswith("@")
    ]


def _rule(selector: str) -> dict[str, str]:
    found = [declarations for name, declarations in _top() if name == selector]
    assert len(found) == 1, f"{selector} is one rule at the top level"
    assert len(dict(found[0])) == len(found[0]), f"{selector} declares a property twice"
    return dict(found[0])


def _pages() -> list[Path]:
    return sorted(TEMPLATES.glob("*.html")) + sorted((TEMPLATES / "partials").glob("*.html"))


def _scripts() -> list[tuple[str, str]]:
    """site.js, the service worker, and every script the templates carry."""
    found = [("site.js", (ROOT / "site.js").read_text(encoding="utf-8"))]
    for folder in (TEMPLATES, TEMPLATES / "partials"):
        found += [(f"{folder.name}/{where}", script) for where, script in script_sources(folder)]
    return found


class PaletteTests(unittest.TestCase):
    def test_rules_stand_at_the_top_level_or_directly_inside_media_and_nowhere_else(self):
        """Where a rule stands decides whether it applies, so the stylesheet keeps to a shape that can be read.

        A rule nested in another rule, @media inside @media, a block that is
        never closed and text outside any block are refused. So is every
        at-rule but @media.
        """
        blocks, loose = _blocks()
        _, shape = _read()
        self.assertEqual({name.lower() for name in re.findall(r"@([A-Za-z-]+)", shape)}, AT_RULES)
        self.assertEqual(loose.strip(), "", "text outside any block")
        for around, prelude, _, closed in blocks:
            self.assertTrue(closed, f"{prelude} is never closed")
            if around:
                self.assertEqual(len(around), 1, f"{prelude} is nested in {' > '.join(around)}")
                self.assertRegex(around[0], r"(?i)^@media\b", f"{prelude} is nested in {around[0]}")
                self.assertFalse(prelude.startswith("@"), f"{prelude} stands inside {around[0]}")
            elif prelude.startswith("@"):
                self.assertRegex(prelude, r"(?i)^@media\b")
            self.assertNotEqual(prelude, "", "a block without a selector")

    def test_the_role_block_is_the_first_rule_and_has_kalivs_values(self):
        selector, declarations = _top()[0]
        self.assertEqual(selector, ":root")
        self.assertEqual({name: value.upper() for name, value in declarations}, KALIV_ROLES)
        self.assertEqual(len(declarations), len(KALIV_ROLES), "each role is declared once in the block")
        around, prelude, first, _ = _blocks()[0][0]
        self.assertEqual((around, prelude, first), ((), ":root", declarations), "the role block is the first block of the file")

    def test_a_role_is_declared_nowhere_else_and_the_sites_own_names_only_where_listed(self):
        """A role declared a second time wins the cascade, wherever it is declared. So does a re-pointed name.

        `body { --focus: var(--kaliv-dark-canvas); }` names no colour, points
        at a role that exists, and makes the focus ring the colour of the page.
        """
        declared = [
            (around, prelude, name, value)
            for around, prelude, declarations, _ in _blocks()[0][1:]
            for name, value in declarations
            if name.startswith("--")
        ]
        for _, prelude, name, _ in declared:
            self.assertNotIn(name, KALIV_ROLES, f"{name} is declared again in {prelude}")
        expected = [((), selector, name, f"var({role})") for (selector, name), role in ALIAS_DECLARATIONS.items()]
        expected += [((), selector, name, value) for (selector, name), value in OTHER_DECLARATIONS.items()]
        self.assertEqual(sorted(declared), sorted(expected))
        self.assertLessEqual(set(ALIAS_DECLARATIONS.values()), set(KALIV_ROLES))

    def test_no_rule_names_a_colour_of_its_own(self):
        """Below the role block a colour is a role.

        Hex and rgb()/rgba() are read as values. Every other way of naming a
        colour is refused: a colour keyword, hsl(), oklch(), color-mix() and
        the rest cannot be held to a list of values.
        """
        own, refused = [], []
        for index, (_, prelude, declarations, _) in enumerate(_blocks()[0]):
            for name, value in declarations:
                literals, other = colours_in(value)
                refused += [f"{prelude} {{ {name}: {item} }}" for item in other]
                if index == 0 and name in KALIV_ROLES:
                    continue
                own += [f"{prelude} {{ {name}: #{literal} }}" for literal in literals]
        self.assertEqual(own, [])
        self.assertEqual(refused, [])

    def test_every_role_used_is_declared_and_every_role_is_used(self):
        used = {
            name
            for _, _, declarations, _ in _blocks()[0]
            for _, value in declarations
            for name in re.findall(r"var\(\s*(--[A-Za-z0-9_-]+)", value)
        }
        self.assertLessEqual(used, set(KALIV_ROLES) | ALIASES | OTHER_PROPERTIES)
        self.assertLessEqual(set(KALIV_ROLES), used, "a declared role nothing uses is a leftover")

    def test_the_rules_for_focus_are_exactly_these_and_stand_at_the_top_level(self):
        """A focus rule inside @media applies only when the condition holds, and `a { outline: none }` needs no :focus."""
        blocks, _ = _blocks()
        focus = [(around, prelude, declarations) for around, prelude, declarations, _ in blocks if ":focus" in prelude]
        self.assertEqual(focus, [((), selector, declarations) for selector, declarations in FOCUS_RULES])
        elsewhere = [
            f"{prelude} {{ {name}: {value} }}"
            for around, prelude, declarations, _ in blocks
            for name, value in declarations
            if (name.startswith("outline") or name == "all") and (around, prelude, declarations) not in focus
        ]
        self.assertEqual(elsewhere, [])

    def test_print_is_dark_ink_on_paper_and_the_ink_is_used_nowhere_else(self):
        """A printer leaves backgrounds out, so the dark theme's light text has to be replaced on paper.

        The print block is one block at the top level. `!important` is used
        only where IMPORTANT lists it, so no rule can be set above the print
        rule; and the ink is named twice in the file, where it is declared and
        here.
        """
        blocks, _ = _blocks()
        clean, _ = _read()
        printing = [(around, prelude) for around, prelude, _, _ in blocks if re.search(r"(?i)^@media\b.*\bprint\b", prelude)]
        self.assertEqual(printing, [((), "@media print")])
        everything = [declarations for around, prelude, declarations, _ in blocks if around == ("@media print",) and prelude == "*"]
        self.assertEqual(everything, [PRINT_EVERYTHING])
        important = [
            (around, prelude, name)
            for around, prelude, declarations, _ in blocks
            for name, value in declarations
            if re.search(r"!\s*important", value, flags=re.IGNORECASE)
        ]
        self.assertEqual(important, IMPORTANT)
        self.assertEqual(len(re.findall(rf"{PRINT_INK}(?![\w-])", clean)), 2)

    def test_the_whole_site_stands_on_the_dark_canvas(self):
        selector, declarations = _top()[1]
        self.assertEqual(selector, ":root")
        self.assertEqual(dict(declarations)["color-scheme"], "dark")
        body = _rule("body")
        self.assertEqual(body["background"], "var(--paper)")
        self.assertEqual(body["color"], "var(--ink)")
        self.assertEqual(_rule(".site-header")["background"], "var(--dark)")
        for page in ("404", "offline"):
            self.assertEqual(_rule(f":where(.page-{page}) body")["background"], "var(--kaliv-dark-canvas)")
            self.assertEqual(_rule(f":root:where(.page-{page})")["color-scheme"], "dark")

    def test_the_primary_action_is_the_kaliv_gold_button(self):
        primary = _rule(".primary")
        self.assertEqual(primary["background"], "var(--kaliv-gold-fill)")
        self.assertEqual(primary["color"], "var(--kaliv-gold-on)")

    def test_site_css_is_the_only_stylesheet_and_no_template_styles_itself(self):
        for path in _pages():
            text = path.read_text(encoding="utf-8")
            page = read_page(text)
            self.assertEqual(raw_text_elements(text, "style") + page.raw["style"], [], f"{path.name} has a <style> element")
            self.assertEqual(attribute_values(text, ("style",)), [], f"{path.name} has a style attribute")
            sheets = [
                dict(attributes).get("href")
                for tag, attributes in page.tags
                if tag == "link" and "stylesheet" in (dict(attributes).get("rel") or "").lower()
            ]
            self.assertLessEqual(set(sheets), {"/site.css"}, f"{path.name} links {sheets}")

    def test_the_only_colour_in_a_template_is_the_theme_colour(self):
        for path in _pages():
            found = [
                (where, name, value)
                for _, rules in markup_css_sources(path.name, path.read_text(encoding="utf-8"), page=True)
                for where, declarations in rules
                for name, value in declarations
            ]
            for where, name, value in found:
                self.assertEqual(where, "meta content, parsed", f"{path.name}: {where} {name}={value}")
                self.assertEqual(value, THEME_COLOUR, f"{path.name}: theme-color is {value}")
            if path.parent == TEMPLATES:
                self.assertEqual(len(found), 1, f"{path.name} names its theme colour once")

    def test_the_manifest_has_the_same_theme_colour(self):
        manifest = json.loads((ROOT / "site.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(manifest["background_color"], THEME_COLOUR)
        self.assertEqual(manifest["theme_color"], THEME_COLOUR)
        self.assertNotRegex(json.dumps({**manifest, "background_color": "", "theme_color": ""}), r"#[0-9A-Fa-f]{3,8}\b")

    def test_templates_are_divided_the_same_way_by_both_readers(self):
        """A template is read by an HTML parser and as text. Where the two see different elements, neither is trusted."""
        problems = [
            f"{path.name}: {problem}" for path in _pages() for problem in page_problems(path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(problems, [])

    def test_scripts_do_not_touch_presentation(self):
        """No script here sets a style. The list of what a script may touch on a style object is empty."""
        offences = [
            f"{where}: {offence}" for where, script in _scripts() for offence in script_offences(script, frozenset())
        ]
        self.assertEqual(offences, [])
        for where, script in _scripts():
            self.assertNotRegex(script, r"(?<![\w-])--kaliv-[a-z-]+", where)
            self.assertEqual(injected_stylesheets(script), ([], []), f"{where} adds a stylesheet")
            self.assertEqual(markup_css_sources(where, script), [], f"{where} builds markup that styles itself")


if __name__ == "__main__":
    unittest.main()
