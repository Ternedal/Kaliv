# Kaliv — projektsiden kaliv.dk

Dette repository indeholder den offentlige projektside for **Kaliv** og **ModelRig**: [kaliv.dk](https://kaliv.dk/) (dansk) og [kaliv.dk/en/](https://kaliv.dk/en/) (engelsk).

Kaliv er én personlig AI på tværs af Windows, Android, hjemmet (KalivHub) og VR (Quest). ModelRig er den lokale infrastruktur, der holder identitet, hukommelse og tilladelser. Siden forklarer projektet og skelner mellem det, der er udgivet, det der er set på rigtig hardware, og det der stadig mangler bevis.

Repoet er kun websitet. Produktets kode ligger i de repositories, der står under [Relaterede repositories](#relaterede-repositories).

## Udgivelse og kvalifikation

[Kaliv 2.0.23](https://github.com/Ternedal/ModelRig/releases/tag/v2.0.23) blev udgivet 25. december 2026.
[Resultatet fra riggen](https://github.com/Ternedal/ModelRig/issues/2275#issuecomment-8117607579)
den 27. december dækker de syv V1-krav i ADR-SYS-001. Aktivering i drift er slået fra.
[Unified](https://github.com/Ternedal/ModelRig/issues/2264#issuecomment-8235593237) er næste mål.

I manifestformat 2.0 har `v1_proofs` syv poster med de formelle numre 01, 02, 03, 05, 08, 09 og 10.
De tidligere fire overordnede mål kan ikke bruges til at tælle V1-prøverne.
`v1` fastholder den prøvede version og de fire commits, når `latest_release` ændres.
`unified` peger på en separat udviklingsversion.

## Sider

Siderne ligger som skabeloner i `templates/` og bygges til `_site/`:

| Skabelon | Indhold |
|---|---|
| `templates/index.html` | Forside |
| `templates/brief.html` | Kort introduktion til Kaliv |
| `templates/hub.html` | KalivHub — Kaliv i hjemmet |
| `templates/architecture.html` | Systemarkitektur |
| `templates/proofs.html` | Samlede V1-testbeviser |
| `templates/progress.html` | Samlet teknisk status og videre læsning |
| `templates/privacy.html` | Lokal lagring, skyen og adgang til hukommelse |
| `templates/download.html` | Windows-/Android-downloads og SHA-256-kontrol |
| `templates/404.html` | Fejlside |
| `templates/offline.html` | Vises af service workeren uden forbindelse |

## Øvrige filer

| Fil | Rolle |
|---|---|
| `project.json` | Statuskilden: release, gennemgangsdato, commits, bevisstatus og de fælles statusformuleringer (`site_copy`). Buildet skriver også det offentlige manifest herfra |
| `templates/llms.txt`, `templates/sitemap.xml` | Tekstoversigt til sprogmodeller og sitemap, genereret fra statuskilden |
| `templates/service-worker.js` | Cache og offline-side. Cache-navn og precache-liste genereres af buildet |
| `templates/partials/` | Fælles brand, tre primære menupunkter, header og footer |
| `site.css` | Ét fælles layout; egne visninger til offline og 404. Begynder med Kalivs farveroller; alle farver i filen er en af dem |
| `site.js` | Lille bootstrap til service worker, offline og kompatibilitet |
| `robots.txt`, `site.webmanifest`, `CNAME` | Indeksering, webapp-metadata og domæne |
| `assets/` | Hero-billede i tre størrelser, Kaliv-ankh i guld og ikoner |
| `tools/build.py` | Buildet. Kun Pythons standardbibliotek |
| `tools/test_build.py` | Tests af status, fælles komponenter, statisk engelsk og indholdshash |
| `tools/test_palette.py` | Holder farverne i teksten: rollerne i `site.css`, hvor sitets egne navne erklæres, stylesheetets form, temafarven i skabeloner og manifest, og at scripts ikke sætter stil |
| `tools/check-release.py`, `tools/test_release.py` | Ugentlig kontrol af seneste ModelRig-release og tests af rapporteringen |
| `tools/check-site.mjs` | Kontrol af det byggede site i CI |
| `tools/check-palette.mjs` | Farvepåstandene spurgt i Chrome: mørk bund, guld primærknap, print, og at fokusringen faktisk bliver tegnet (billeder med og uden fokus). Køres af `check-site.mjs` |
| `docs/qa/issue-6/` | Målinger og skærmbilleder fra rettelserne i [issue #6](https://github.com/Ternedal/Kaliv/issues/6) |

Sitet har ingen eksterne ressourcer, og buildet har ingen afhængigheder ud over Python 3. [`tools/README.md`](tools/README.md) beskriver markører og filtre i skabelonerne.

## Sprog

Dansk og engelsk bygges fra samme skabelon: dansk til `/` og engelsk til `/en/`. Begge sprog har færdig HTML, almindelige sprog-links og metadata på sidens sprog og virker uden JavaScript. Gamle `?lang=en`-links viderestilles med JavaScript; øvrige query-parametre og fragmentet bevares.

Når du ændrer en tekst, skal både elementets indhold (dansk) og `data-en` rettes. Attributoversættelser som `data-en-aria-label` og `data-en-content` bygges på samme måde. Oversættelsesattributterne findes kun i skabelonerne.

Omtal Kaliv kønsneutralt: brug navnet eller klienten frem for kønnede pronominer. Hold introduktionen konkret om, hvad man kan gøre med Kaliv; avatar- og kropsbegreber bruges som tekniske beskrivelser.

## Opdatering af status

Ret status ét sted: `project.json`. Release, gennemgangsdato, commit-snapshot og bevisstatus hentes derfra til alle sider, `llms.txt`, sitemap og JSON-LD, når sitet bygges. En ukendt markør i en skabelon stopper buildet.

Hent version, datoer og commit-id'er fra GitHub, når du retter dem. Behold de historiske testdatoer, når kun gennemgangsdatoen ændres. Siden må ikke beskrive noget som bevist, før beviset findes.

`downloads` samler filnavne og links til den gennemgåede release. Kontrollér dem
mod releasens Assets og `SHA256SUMS.txt`, når versionen ændres. Downloadsidens
fil-links følger den viste version; linket til seneste udgivelse peger altid på
GitHubs `releases/latest`. KalivNexus og LanguageRig beskrives i manifestet og
`llms.txt` med deres aktuelle grænser, adskilt fra V1-beviserne.

`kaliv_vr` beskriver den implementerede Quest-klient og dens kilde/byggevejledning.
Implementering og samlet fysisk V1-kvalifikation er separate felter. Forsiden
fokuserer på appsene; arkitektur og testbeviser findes via teknisk status.
Checksumvejledningen på downloadsiden åbnes med et almindeligt details-element,
som virker uden JavaScript.

Windows-krav og startkommando følger `downloads.windows`: Java-version, filnavn
og desktopvejledning. Riggens startguide følger den gennemgåede release; VR-linket
går direkte til byggeafsnittet. Sprogskift bevarer det aktuelle afsnit med et lille
progressivt script; de statiske sproglinks fungerer fortsat uden JavaScript.

## Cache

Der er ingen versionsnumre at vedligeholde. Buildet giver CSS, JavaScript, billeder og manifest en indholdshash i deres URL, og service workerens cache-navn følger det samlede output.

## Build og lokal visning

```bash
python3 tools/build.py
python3 -m unittest discover -s tools -p 'test_*.py' -v
python3 -m http.server 8000 --directory _site
```

På Windows kan de samme kommandoer køres med `py` i stedet for `python3`; se [statusvejledningen](tools/README.md).

Åbn `http://localhost:8000/` og `http://localhost:8000/en/`. `_site/` er genereret og committes ikke. Ryd sitets data i browseren, hvis du ser en gammel version; service workeren gemmer filerne.

## Publicering

Hvert push til `main` kører `.github/workflows/pages.yml`. Den bygger med `tools/build.py` og publicerer kun `_site/` til GitHub Pages på domænet i `CNAME` (kaliv.dk). Skabeloner, værktøjer og denne README publiceres ikke.

`.github/workflows/site-checks.yml` kører på hver pull request og på `main`: build og tests, markup, links, visning ved flere skærmbredder, tilgængelighed, cache og Lighthouse. Rapporterne ligger som artefakt på kørslen.

`.github/workflows/release-drift.yml` sammenligner statusfilen med seneste offentlige ModelRig-release hver mandag kl. 07.20 UTC. Ved afvigelse opretter eller opdaterer den én opgave fra GitHub Actions; den ændrer ikke indhold eller bevisstatus. Den kan også startes manuelt, med eller uden oprettelse af opgaven. API-fejl får kørslen til at fejle frem for at blive rapporteret som ajourført.

Planen for sitet og det, der mangler, står i [issue #6](https://github.com/Ternedal/Kaliv/issues/6).

## Relaterede repositories

| Repository | Rolle |
|---|---|
| [ModelRig](https://github.com/Ternedal/ModelRig) | Backend og kontrolplan samt Kaliv-klienterne til Android, Windows og VR |
| [VoiceRig](https://github.com/Ternedal/VoiceRig) | Stemme: bygger `.mrvoice`-stemmeprofiler og leverer lokal tale til ModelRig |
| [BodyRig](https://github.com/Ternedal/BodyRig) | Krop: `.mrbody`-pakker, bevægelse og klon-pipeline |
| [VisionRig](https://github.com/Ternedal/VisionRig) | Syn: kamera- og sensorinput omsat til strukturerede observationer |
| [LanguageRig](https://github.com/Ternedal/LanguageRig) | Tilpasning og evaluering af dansk sprogmodel |
| [KalivNexus](https://github.com/Ternedal/KalivNexus) | Register over eksterne API-kapabiliteter; endnu ikke koblet til ModelRig |
| [KalivHub](https://github.com/Ternedal/KalivHub) | Hjemmeklienten: Home Assistant og Cast til Nest Hub (privat repository) |
| [KalivHub-Receiver](https://github.com/Ternedal/KalivHub-Receiver) | Cast-modtageren, der vises på Nest Hub |
| [SkyPlayer-Engine](https://github.com/Ternedal/SkyPlayer-Engine) | Unity/OpenXR-pakke til afspilning og passthrough i Kaliv VR |

Systemets ansvarsfordeling er defineret i [ModelRig: docs/KALIV_SYSTEM_DEFINITION.md](https://github.com/Ternedal/ModelRig/blob/main/docs/KALIV_SYSTEM_DEFINITION.md).

## Licens

Se [LICENSE](LICENSE).
