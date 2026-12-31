"""Exercise propagation, reproducibility, cache invalidation and build failures."""

import html
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest

from build import PUBLIC_FILES, ROOT, TEMPLATE_FILES, EN_FILES, LEGACY_SCRIPTS, LEGACY_STYLES, REDIRECT, Document, elements, build, page_path


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        inputs = [name for name in PUBLIC_FILES if name not in TEMPLATE_FILES and name not in EN_FILES and name not in LEGACY_SCRIPTS + LEGACY_STYLES]
        inputs += ["templates/" + name for name in TEMPLATE_FILES]
        inputs += [path.relative_to(ROOT).as_posix() for path in (ROOT / "templates/partials").glob("*.html")]
        for name in inputs:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        self.project = json.loads((self.root / "project.json").read_text())

    def save(self):
        (self.root / "project.json").write_text(json.dumps(self.project, ensure_ascii=False), encoding="utf-8")

    def test_reproducible_and_only_public_files(self):
        (self.root / "README.md").write_text("private source", encoding="utf-8")
        first = build(self.root)
        second = build(self.root)
        self.assertEqual(first["files"], second["files"])
        self.assertEqual(first["version"], second["version"])
        self.assertEqual(set(first["files"]), set(PUBLIC_FILES))
        self.assertEqual(len(first["core_assets"]), len(set(first["core_assets"])))
        for path in (self.root / "_site").rglob("*"):
            if path.is_file():
                self.assertIn(path.relative_to(self.root / "_site").as_posix(), PUBLIC_FILES)

    def test_release_and_dates_propagate_from_one_value(self):
        self.project["latest_release"]["version"] = "9.8.7"
        self.project["latest_release"]["published"] = "2030-12-23"
        self.project["updated"] = "2030-12-24"
        self.project["modified"] = "2030-12-25"
        self.save()
        files = build(self.root)["files"]
        for name in ("index.html", "download.html", "proofs.html", "progress.html", "llms.txt"):
            self.assertIn("v9.8.7", files[name].decode(), name)
        for name in ("index.html", "brief.html", "hub.html", "proofs.html", "architecture.html", "progress.html", "sitemap.xml"):
            self.assertIn("2030-12-25", files[name].decode(), name)
        self.assertIn("24. december 2030", files["index.html"].decode())
        self.assertIn("24 December 2030", files["en/index.html"].decode())
        self.assertIn("2030-12-23", files["llms.txt"].decode())
        manifest = json.loads(files["project.json"])
        self.assertTrue(manifest["latest_release"]["tag_url"].endswith("v9.8.7"))
        self.assertEqual(manifest["supporting_evidence"][0]["name"], "Kaliv v9.8.7 release")
        self.assertEqual(manifest["source_snapshot"]["recorded"], self.project["source_snapshot"]["recorded"])

    def test_the_reviewed_date_and_the_modified_date_do_not_stand_in_for_each_other(self):
        # `updated` says when the documented status was last reviewed. `modified`
        # says when the published pages last changed. A release or a change of
        # wording moves the second; only a review moves the first.
        self.project["updated"] = "2030-12-24"
        self.project["modified"] = "2030-12-25"
        self.save()
        files = {name: data.decode() for name, data in build(self.root)["files"].items() if name.endswith((".html", ".xml", ".txt", ".json"))}
        manifest = json.loads(files["project.json"])

        self.assertEqual(manifest["updated"], "2030-12-24")
        self.assertEqual(manifest["qualification_snapshot"]["reviewed"], "2030-12-24")
        self.assertIn("Content reviewed: 2030-12-24.", files["llms.txt"])
        for name, text in (("index.html", "Gennemgået 24. december 2030"), ("progress.html", "Gennemgået 24. december 2030"),
                           ("en/index.html", "Reviewed 24 December 2030"), ("en/progress.html", "Reviewed 24 December 2030")):
            self.assertIn(text, files[name], name)

        self.assertEqual(manifest["modified"], "2030-12-25")
        self.assertEqual(files["sitemap.xml"].count("<lastmod>2030-12-25</lastmod>"), 16)
        self.assertEqual(files["sitemap.xml"].count("<lastmod>"), 16)
        dated = {}
        for name in (name for name in files if name.endswith(".html")):
            for node in elements(Document(files[name]).root):
                if node.tag == "script" and node.attrs.get("type") == "application/ld+json":
                    data = json.loads("".join(node.children))
                    if "dateModified" in data:
                        dated[name] = data["dateModified"]
        pages = ("architecture", "brief", "download", "hub", "index", "privacy", "progress", "proofs")
        self.assertEqual(set(dated), {prefix + page + ".html" for page in pages for prefix in ("", "en/")})
        self.assertEqual(set(dated.values()), {"2030-12-25"})

        # Neither date is to be found where the other one belongs.
        self.assertEqual(files["project.json"].count("2030-12-25"), 1)
        self.assertEqual(files["project.json"].count("2030-12-24"), 2)
        for name, text in files.items():
            if name == "project.json":
                continue
            self.assertNotIn("25. december 2030", text, name)
            self.assertNotIn("25 December 2030", text, name)
            if name != "llms.txt":
                self.assertNotIn("2030-12-24", text, name)
        self.assertNotIn("2030-12-25", files["llms.txt"])

    def test_the_modified_date_cannot_be_older_than_what_it_covers(self):
        self.project["latest_release"]["published"] = "2030-06-01"
        self.project["updated"] = "2030-06-01"
        self.project["modified"] = "2030-06-01"
        self.save()
        build(self.root)
        for change in ({"updated": "2030-06-02"}, {"published": "2030-06-02"}):
            project = json.loads(json.dumps(self.project))
            project["updated"] = change.get("updated", project["updated"])
            project["latest_release"]["published"] = change.get("published", project["latest_release"]["published"])
            (self.root / "project.json").write_text(json.dumps(project, ensure_ascii=False), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "modified must not be earlier"):
                build(self.root)

    def test_proof_state_changes_counts_labels_and_descriptions(self):
        self.project["v1_proofs"][0]["status"] = "open"
        self.save()
        files = build(self.root)["files"]
        self.assertNotIn("6/7", files["index.html"].decode())
        self.assertNotIn("6/7", files["brief.html"].decode())
        self.assertIn("V1-kriterier: 6 af 7 bekræftet", files["proofs.html"].decode())
        self.assertIn("V1-kriterier: 6 af 7 bekræftet", files["progress.html"].decode())
        self.assertIn('>Bekræftet</span>', files["proofs.html"].decode())
        self.assertIn('>Confirmed</span>', files["en/proofs.html"].decode())
        self.assertIn("INCOMPLETE (6/7)", files["llms.txt"].decode())

        self.assertIn('>Ikke bekræftet</span>', files["proofs.html"].decode())
        self.assertIn('>Not confirmed</span>', files["en/proofs.html"].decode())

    def test_qualification_is_bound_to_the_recorded_release(self):
        self.project["latest_release"]["version"] = "9.8.7"
        self.save()
        files = build(self.root)["files"]
        status = json.loads(files["project.json"])["release_status"]
        self.assertIn("v" + self.project["v1"]["version"] + " V1: QUALIFIED (7/7)", status)
        self.assertNotIn("9.8.7", status)
        self.assertIn(self.project["v1"]["source"], files["en/proofs.html"].decode())

    def test_missing_evidence_and_duplicate_gates_stop_the_build(self):
        gate = self.project["v1_proofs"][0]
        for field, value in (("id", "G02"), ("digest", "")):
            before = gate[field]
            gate[field] = value
            self.save()
            with self.assertRaises(ValueError):
                build(self.root)
            gate[field] = before
        del self.project["v1"]["pins"]["VoiceRig"]
        self.save()
        with self.assertRaises(ValueError):
            build(self.root)

    def test_historical_heads_are_resolved_in_pages_and_manifest(self):
        key = "KalivHub-Receiver@physical-proof"
        self.project["source_snapshot"]["heads"][key] = "123abcd" + "0" * 33
        self.save()
        files = build(self.root)["files"]
        self.assertIn("123abcd", files["hub.html"].decode())
        self.assertIn("123abcd" + "0" * 33, files["llms.txt"].decode())
        manifest = json.loads(files["project.json"])
        receiver = next(item for item in manifest["components"] if item["name"] == "KalivHub-Receiver")
        self.assertIn("123abcd", receiver["status"])

    def test_asset_and_html_changes_invalidate_cache(self):
        before = build(self.root)
        target = self.root / "site.css"
        target.write_bytes(target.read_bytes() + b"\n/* changed CSS */\n")
        after = build(self.root)
        self.assertNotEqual(before["version"], after["version"])
        self.assertNotEqual(before["versions"]["site.css"], after["versions"]["site.css"])
        self.assertIn("site.css?v=" + after["versions"]["site.css"], after["files"]["index.html"].decode())
        self.assertIn("./site.css?v=" + after["versions"]["site.css"], after["core_assets"])
        for alias in LEGACY_STYLES:
            self.assertIn("site.css?v=" + after["versions"]["site.css"], after["files"][alias].decode())
        template = self.root / "templates/index.html"
        template.write_text(template.read_text() + "\n<!-- changed HTML -->\n", encoding="utf-8")
        self.assertNotEqual(after["version"], build(self.root)["version"])

    def test_generated_asset_urls_match_file_contents(self):
        import hashlib
        from urllib.parse import parse_qs, urlsplit
        result = build(self.root)
        for path in result["core_assets"]:
            url = urlsplit(path)
            if "v" in parse_qs(url.query):
                name = url.path.removeprefix("./")
                expected = hashlib.sha256(result["files"][name]).hexdigest()[:12]
                self.assertEqual(parse_qs(url.query)["v"], [expected])
        worker = result["files"]["service-worker.js"].decode()
        self.assertEqual(json.loads(re.search(r"const CORE_ASSETS = (\[[\s\S]*?\]);", worker)[1]), result["core_assets"])

    def test_invalid_template_preserves_last_valid_output(self):
        before = build(self.root)
        template = self.root / "templates/index.html"
        template.write_text(template.read_text() + "{{ missing.value }}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unknown template value"):
            build(self.root)
        self.assertEqual((self.root / "_site/index.html").read_bytes(), before["files"]["index.html"])

    def test_english_is_static_with_matching_metadata(self):
        result = build(self.root)
        for name in EN_FILES:
            document = Document(result["files"][name].decode())
            nodes = list(elements(document.root))
            self.assertEqual(next(n for n in nodes if n.tag == "html").attrs["lang"], "en")
            self.assertFalse(any(key.startswith(("data-en", "data-da")) for n in nodes for key in n.attrs))
            title = next(n for n in nodes if n.tag == "title")
            self.assertTrue(title.children)
            canonical = next((n.attrs["href"] for n in nodes if n.tag == "link" and n.attrs.get("rel") == "canonical"), None)
            if canonical:
                self.assertEqual(canonical, "https://kaliv.dk" + page_path(name.removeprefix("en/"), "en"))
                self.assertEqual(next(n.attrs["content"] for n in nodes if n.tag == "meta" and n.attrs.get("property") == "og:locale"), "en_US")
            for n in nodes:
                if n.tag == "script" and n.attrs.get("type") == "application/ld+json":
                    structured = json.loads("".join(n.children))
                    self.assertEqual(structured["inLanguage"], "en")
                    self.assertEqual(structured["url"], canonical)
        self.assertIn("Your personal AI.", result["files"]["en/index.html"].decode())
        self.assertNotIn("?lang=en", result["files"]["sitemap.xml"].decode())
        self.assertIn("https://kaliv.dk/en/", result["files"]["llms.txt"].decode())

    def test_language_links_work_without_translation_scripts(self):
        result = build(self.root)
        for filename in ("brief.html", "en/brief.html"):
            nodes = list(elements(Document(result["files"][filename].decode()).root))
            controls = [n for n in nodes if n.tag == "a" and n.attrs.get("data-language") in ("da", "en")]
            self.assertEqual({n.attrs["href"] for n in controls}, {"/brief.html", "/en/brief.html"})
            self.assertEqual(sum(n.attrs.get("aria-current") == "page" for n in controls), 1)
        for alias in LEGACY_SCRIPTS:
            self.assertIn("location.replace(target.href)", result["files"][alias].decode())

    def test_shared_brand_reaches_both_languages_and_each_navigation_is_current(self):
        partial = self.root / "templates/partials/brand.html"
        partial.write_text(partial.read_text().replace("<strong>Kaliv</strong>", "<strong>Kaliv build test</strong>"))
        result = build(self.root)
        for name in ("index", "brief", "hub", "architecture", "proofs", "progress", "download", "privacy"):
            for prefix in ("", "en/"):
                html = result["files"][prefix + name + ".html"].decode()
                self.assertIn("<strong>Kaliv build test</strong>", html)
                nodes = list(elements(Document(html).root))
                styles = [n for n in nodes if n.tag == "link" and n.attrs.get("rel") == "stylesheet"]
                self.assertEqual(len(styles), 1)
                self.assertTrue(styles[0].attrs["href"].startswith("/site.css?v="))
                self.assertFalse(any(n.tag == "style" or (n.tag == "script" and not n.attrs.get("src") and n.attrs.get("type") != "application/ld+json" and "".join(n.children) != REDIRECT) for n in nodes))
                nav = next(n for n in nodes if n.tag == "nav" and n.attrs.get("class") in ("header-actions", "primary-nav"))
                current = [n for n in nav.children if not isinstance(n, str) and n.attrs.get("aria-current") == "page"]
                self.assertEqual(len(current), 1 if name in ("brief", "download") else 0)
                if current:
                    self.assertEqual(current[0].attrs["href"], "/" + prefix + name + ".html")

    def test_partial_failures_preserve_last_valid_output(self):
        before = build(self.root)
        partial = self.root / "templates/partials/brand.html"
        for source, message in (('{% include "missing" %}', "Unknown partial"), ('{% include "brand" %}', "Circular partial")):
            partial.write_text(source)
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                build(self.root)
            self.assertEqual((self.root / "_site/index.html").read_bytes(), before["files"]["index.html"])

    def test_csp_precedes_resources_and_tracks_generated_inline_metadata(self):
        from base64 import b64encode
        from hashlib import sha256
        before = build(self.root)
        for name, data in before["files"].items():
            if not name.endswith(".html"):
                continue
            nodes = list(elements(Document(data.decode()).root))
            self.assertFalse(any(key.lower().startswith("on") for node in nodes for key in node.attrs), name)
            head = next(n for n in nodes if n.tag == "head")
            children = [n for n in head.children if not isinstance(n, str)]
            self.assertIn("charset", children[0].attrs)
            self.assertEqual(children[1].attrs.get("http-equiv"), "Content-Security-Policy")
            policy = children[1].attrs["content"]
            self.assertNotIn("unsafe-", policy)
            self.assertIn("worker-src 'self'", policy)
            self.assertIn("base-uri 'none'", policy)
            self.assertNotIn("frame-ancestors", policy)
            for script in (n for n in nodes if n.tag == "script" and not n.attrs.get("src")):
                digest = b64encode(sha256("".join(script.children).encode()).digest()).decode()
                self.assertIn("'sha256-" + digest + "'", policy)
        self.project["modified"] = "2030-12-24"
        self.save()
        after = build(self.root)
        def policy(result):
            return next(n.attrs["content"] for n in elements(Document(result["files"]["en/index.html"].decode()).root) if n.attrs.get("http-equiv") == "Content-Security-Policy")
        self.assertNotEqual(policy(before), policy(after))

    def test_legacy_language_redirect_is_early_without_blocking_site_js(self):
        files = build(self.root)["files"]
        self.assertNotIn("location.replace", files["site.js"].decode())
        for name, data in files.items():
            if not name.endswith(".html"):
                continue
            nodes = list(elements(Document(data.decode()).root))
            self.assertFalse(any("blocking" in node.attrs for node in nodes), name)
            head = next(n for n in nodes if n.tag == "head")
            children = [n for n in head.children if not isinstance(n, str)]
            redirects = [n for n in nodes if n.tag == "script" and "".join(n.children) == REDIRECT]
            self.assertEqual(len(redirects), 0 if name.startswith("en/") else 1, name)
            if redirects:
                self.assertIs(children[2], redirects[0], name)
            self.assertTrue(any(n.tag == "script" and n.attrs.get("src", "").startswith("/site.js?v=") and "defer" in n.attrs for n in nodes), name)

    def test_visible_evidence_and_bilingual_page_structure(self):
        files = build(self.root)["files"]
        for name in ("index.html", "brief.html", "download.html", "progress.html", "proofs.html", "hub.html", "architecture.html", "privacy.html"):
            structures = []
            for prefix in ("", "en/"):
                document = Document(files[prefix + name].decode())
                main = next(n for n in elements(document.root) if n.tag == "main")
                structures.append([(n.tag, n.attrs.get("id"), n.attrs.get("role")) for n in elements(main)])
                def public_text(node):
                    if isinstance(node, str):
                        return node
                    if node.tag in ("details", "script", "style"):
                        return ""
                    return " ".join(public_text(child) for child in node.children)
                text = public_text(main)
                self.assertNotRegex(text, r"\b[0-9a-f]{7,40}\b|(?:PR|issue)\s*#?\d+|NotFoundError")
                self.assertNotRegex(text, r"\bUdviklet\b|\bDeveloped\b")
            self.assertEqual(structures[0], structures[1], name)

    def test_first_run_guide_says_what_listening_on_the_network_exposes(self):
        # MODELRIG_HOST=0.0.0.0 binds every IPv4 interface, not only the home
        # network, and the backend is plain HTTP. The guide has to say so. It
        # must not leave the address or the port to a default: a variable stays
        # set in a PowerShell window, and a configuration file can set both.
        # And it must not present the firewall rule as more than it is, send
        # the reader on to grant another permission in the firewall's dialog,
        # or hand out a recipe for removing firewall rules: at the dialog the
        # guide says stop, and have the configuration examined first.
        files = {name: data.decode() for name, data in build(self.root)["files"].items() if name.endswith("download.html")}
        server = ".\\modelrig-server-windows-x64.exe"
        rule = ('New-NetFirewallRule -DisplayName "Kaliv ModelRig LAN" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8080 '
                '-Program "C:\\Kaliv\\modelrig-server-windows-x64.exe" -RemoteAddress LocalSubnet -Profile Private')
        program = '  -Program "C:\\Kaliv\\modelrig-server-windows-x64.exe" `'
        port = '$env:MODELRIG_PORT = "8080"'
        loopback = '$env:MODELRIG_HOST = "127.0.0.1"'
        wildcard = '$env:MODELRIG_HOST = "0.0.0.0"'
        cases = (
            ("download.html",
             "alle maskinens IPv4-netværk, ikke kun dit hjemmenet",
             "Åbn ikke port 8080 i routeren",
             ("en tilladelse, ikke en spærring",
              "hvis Windows Firewall er slået til og blokerer indgående forbindelser",
              "hvis ingen anden regel giver serveren eller port 8080 bredere adgang",
              "ikke ét bestemt hjemmenet"),
             "en anden regel kan gøre det",
             ("så giv ikke adgang dér",
              "Et ja opretter en ny tilladelse ved siden af reglen ovenfor; gå ikke ud fra, at den er begrænset til port 8080 eller riggens subnet",
              "opretter blokeringsregler, og en blokering vinder over reglen ovenfor",
              "start den ikke på netværket igen, før netværkets profil og firewallens regler for programmet er undersøgt og årsagen rettet",
              "Slet ikke firewall-regler for at komme videre, før du ved, hvad de gør"),
             ("Reglen tillader kun", "Uden MODELRIG_HOST", "skal ikke kunne nås", "tillad kun private netværk",
              "eneste regel for programmet", "Fjern regler")),
            ("en/download.html",
             "every IPv4 network the machine is on, not just your home network",
             "Do not open port 8080 in your router",
             ("a permission, not a barrier",
              "if Windows Firewall is on and blocks inbound connections",
              "if no other rule gives the server or port 8080 wider access",
              "not one particular home network"),
             "another rule may",
             ("do not grant access there",
              "A yes creates a new permission beside the rule above; do not assume it is limited to port 8080 or to the rig's subnet",
              "creates block rules, and a block wins over the rule above",
              "do not start it on the network again until the network's profile and the firewall's rules for the program have been examined and the cause fixed",
              "Do not delete firewall rules to get past it before you know what they do"),
             ("The rule only allows", "Without MODELRIG_HOST", "should not be reachable", "allow private networks only",
              "the only rule for the program", "Remove rules")),
        )
        for name, scope, router, limits, public, dialog, promises in cases:
            page = files[name]
            text_only = html.unescape(page)
            for text in (scope, "HTTP", router, public, *dialog):
                self.assertIn(text, text_only, f"{name}: {text}")
            for text in promises:
                self.assertNotIn(text, text_only, f"{name}: {text}")

            # A line that names the server program is one of three, written
            # exactly: a start, the pairing command, or the rule's -Program.
            # A line that names the address or the port is one of three too.
            # There are two starts. Each has its address and port set before
            # it in the same block: the first loopback, the second and last
            # the wildcard.
            blocks = [html.unescape(block) for block in re.findall(r"<pre[^>]*>(.*?)</pre>", page, re.S)]
            starts = []
            for block in blocks:
                lines = block.splitlines()
                for number, line in enumerate(lines):
                    if re.search(r"(?i)modelrig-server", line):
                        self.assertIn(line, (server, server + " -pair", program), name)
                    if re.search(r"(?i)modelrig_(host|port)", line):
                        self.assertIn(line, (loopback, wildcard, port), name)
                    if line == server:
                        starts.append("\n".join(lines[:number]))
            self.assertEqual(len(starts), 2, name)
            for before, address in zip(starts, (loopback, wildcard)):
                self.assertEqual(re.findall(r"^\$env:MODELRIG_HOST = .*$", before, re.M), [address], name)
                self.assertEqual(re.findall(r"^\$env:MODELRIG_PORT = .*$", before, re.M), [port], name)
            self.assertEqual(page.count("$env:MODELRIG_HOST"), 2, name)

            # The rule is one command, written over several lines. A backtick
            # continues a line only if nothing follows it. It is the page's
            # only firewall command: nothing here removes, changes or lists
            # rules.
            written = next(block for block in blocks if block.startswith("New-NetFirewallRule"))
            self.assertNotRegex(written, r"`[^\n]", name)
            self.assertEqual(" ".join(written.replace("`\n", " ").split()), rule, name)
            self.assertEqual(re.findall(r"(?i)[a-z]+-netfirewall[a-z]*", text_only), ["New-NetFirewallRule"], name)
            self.assertNotRegex(text_only, r"(?i)netsh|advfirewall", name)

            # Read in this order: the local start, what the wildcard covers,
            # the rule, what the rule does not do, and only then the start on
            # the network.
            order = [text_only.index(loopback), text_only.index(scope), text_only.index("<pre>New-NetFirewallRule")]
            order += [text_only.index(text) for text in limits]
            order.append(text_only.index(wildcard))
            self.assertEqual(order, sorted(order), name)

    def test_downloads_follow_the_reviewed_release_and_share_links_with_manifest(self):
        self.project["latest_release"]["version"] = "9.8.7"
        self.project["downloads"]["windows"]["java_version"] = 99
        self.save()
        files = build(self.root)["files"]
        manifest = json.loads(files["project.json"])
        for locale in ("", "en/"):
            html = files[locale + "download.html"].decode()
            for name in ("windows", "android", "checksums"):
                asset = manifest["downloads"][name]
                self.assertTrue(asset["url"].startswith("https://github.com/Ternedal/ModelRig/releases/download/v9.8.7/"))
                self.assertIn(asset["url"], html)
            self.assertIn("-LiteralPath", html)
            self.assertIn("-Algorithm SHA256", html)
            self.assertIn(manifest["latest_release"]["url"], html)
            self.assertIn("Java 99", html)
            self.assertIn('java -jar ".\\Kaliv-windows-x64-9.8.7.jar"', html)
            self.assertIn(manifest["downloads"]["windows"]["setup_url"], html)
        self.assertEqual(manifest["downloads"]["windows"]["filename"], "Kaliv-windows-x64-9.8.7.jar")
        self.assertIn("/v9.8.7/", manifest["downloads"]["windows"]["setup_url"])
        self.assertIn("/v9.8.7/", manifest["downloads"]["setup_url"])

    def test_ecosystem_status_has_one_source_and_does_not_change_proof_states(self):
        for name in ("KalivNexus", "LanguageRig"):
            component = next(item for item in self.project["components"] if item["name"] == name)
            component["status"] = name + " status propagation test"
        self.save()
        files = build(self.root)["files"]
        manifest = json.loads(files["project.json"])
        for name in ("KalivNexus", "LanguageRig"):
            self.assertIn("https://github.com/Ternedal/" + name, manifest["repositories"])
            self.assertIn(name + " status propagation test", files["llms.txt"].decode())
        self.assertEqual([item["status"] for item in manifest["v1_proofs"]], ["closed"] * 7)

    def test_vr_implementation_is_visible_without_promoting_system_qualification(self):
        self.project["kaliv_vr"]["status_da"] = "VR status fra manifest"
        self.project["kaliv_vr"]["status_en"] = "VR status from manifest"
        self.save()
        files = build(self.root)["files"]
        for locale, label in (("", "VR status fra manifest"), ("en/", "VR status from manifest")):
            for page in ("index.html", "progress.html"):
                self.assertIn(label, files[locale + page].decode())
            download = files[locale + "download.html"].decode()
            self.assertIn(self.project["kaliv_vr"]["setup_url"], download)
            self.assertNotIn("KalivVR-dev.apk", download)
            home = list(elements(Document(files[locale + "index.html"].decode()).root))
            nav = next(n for n in home if n.tag == "nav" and n.attrs.get("class") == "primary-nav")
            links = [n for n in nav.children if not isinstance(n, str) and n.tag == "a"]
            self.assertEqual(len(links), 3)
            self.assertTrue(any(n.attrs["href"].endswith("#vr") for n in links))
            self.assertFalse(any("proofs.html" in n.attrs["href"] or "progress.html" in n.attrs["href"] for n in links))
        self.assertIn(self.project["kaliv_vr"]["source_url"], files["llms.txt"].decode())
        manifest = json.loads(files["project.json"])
        self.assertEqual([p["status"] for p in manifest["v1_proofs"]], ["closed"] * 7)


if __name__ == "__main__":
    unittest.main()
