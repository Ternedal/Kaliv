# Build og status

Kør fra repo-roden:

```powershell
py tools\build.py
py -m unittest discover -s tools -p "test_*.py" -v
py -m http.server 8000 --directory _site
```

`project.json` er kilden til release, gennemgangsdato, historiske commits og
bevisstatus. `site_copy` samler de fælles statusformuleringer. Behold de historiske
testdatoer, når kun hjemmesidens gennemgangsdato ændres. Produktpåstande og
bevisstatus skal fortsat være dokumenterede og godkendte.

Siderne ligger i `templates/`. Fælles elementer hentes med `{% include "header" %}` fra `templates/partials/`. Headerens sidetitel og aktive navigation vælges af buildet. Forsiden har sin egen layoutvariant med samme brand og navigationslinks. Alle sider bruger `site.css`; `:where(...)` afgrænser varianterne uden at øge selectorernes specificitet. Ukendte eller cirkulære includes stopper buildet.

Markører som `{{ latest_release.version }}` og
`{{ updated | date_da }}` henter værdier fra statuskilden. `short`, `date_en`,
`capitalize`, `lower` og `json` er også understøttet. HTML og attributter escapes;
`json` bruges til JavaScript-værdier. Ukendte markører stopper buildet.

Buildet genererer sider, llms.txt, sitemap, JSON-LD og det offentlige project.json
til `_site/`. Det offentlige manifest indeholder opløste værdier. `site_copy`
bruges kun under buildet. Kildeskabeloner og værktøjer publiceres ikke.

Dansk og engelsk genereres fra de samme skabeloner. Dansk står i elementets tekst;
`data-en` og fx `data-en-aria-label` angiver den engelske værdi. Buildet fjerner
oversættelsesattributterne og skriver færdig HTML til `/` og `/en/`, inklusive
metadata, lokale links og sprogkontroller. Begge sprog virker uden JavaScript.
Gamle `?lang=en`-links viderestilles med et lille script, som bevarer øvrige
query-parametre og fragmentet. De gamle script-URL'er bevares som kompatibilitet
for allerede cachede sider. Den fælles bootstrap håndterer viderestilling,
kompatibilitet, offline og service worker; der er ingen runtime-oversættelse.

CSS, JavaScript, billeder og manifest får indholdshash i deres URL. Workerens
cache-navn afhænger af det samlede output og worker-skabelonen. Precache-listen
genereres fra den eksplicitte publiceringsliste og de små ikoner. Der skal ikke
længere vedligeholdes `vXX`-numre. Workerens URL er uændret, og gamle side-links
virker fortsat. Nye engelske links peger direkte på `/en/`.

GitHub Pages bygger med samme Python-script og publicerer kun `_site/`.
Genereret output committes ikke. Buildet har ingen eksterne afhængigheder.

## Content Security Policy

Buildet indsætter en CSP som det første element efter charset på alle sider.
Kun sitets egne scripts, styles, billeder, forbindelser, worker og manifest er
tilladt. Inline-kode og inline-styles tillades ikke generelt. JSON-LD får en
SHA-256-tilladelse beregnet fra den færdige tekst, inklusive sprog og statusdato.
Der er ingen `unsafe-inline` eller `unsafe-eval`.

Meta-CSP understøtter ikke `frame-ancestors`, `sandbox`, `report-uri` eller
report-only, så de er ikke med. Policyen sætter ikke HTTP-headere og ændrer ikke
GitHub Pages-opsætningen. Se [W3C CSP §3.3](https://www.w3.org/TR/CSP/#meta-element).
CI kontrollerer både almindelig drift uden CSP-brud og at uventede scripts,
styles og en ændret base-URL faktisk blokeres i browseren.

Offlinesidens genforsøg bindes i `site.js`. Et online-signal alene genindlæser
ikke siden: en HEAD-request til det offentlige `project.json` skal lykkes først.
HEAD går uden om workerens GET-cache, og tjekket afbrydes efter fem sekunder.
En allerede startet navigation får forrang. Knappen bliver brugbar igen efter
et mislykket tjek. Offlinesidens ankh bruger den lille fil, som ligger i precache.

## Farver og mærke

Sitet bruger Kalivs farveroller fra ModelRigs tokenfil
(`assets/design/kaliv-ui-guide/kaliv-ui-tokens.json`). Guld på varm sort er
Kalivs identitet, og bunden er tokenfilens varme sort på alle flader; blå er
forbeholdt det, der kører, og sitet viser intet, der kører. Det er besluttet i
ModelRigs DDR-002 (B1) den 13/12-2026. Samme dag afgjorde Anders, at kaliv.dk
er varm sort hele vejen og ikke lys med mørke bånd.

`site.css` begynder med rollerne, skrevet af under de navne, tokenfilens
generator giver dem. Hele sitet bruger det mørke tema. Header og forsidens top
står på bunden (`canvas`); VR-båndet, footer og kortene står på `surface`.
Primærknappen er `--kaliv-gold-fill` med `--kaliv-gold-on`. Under rolleblokken
må en farve kun skrives som `var(--kaliv-…)` eller gennem et af sitets egne
navne (`--ink`, `--muted`, `--paper`, `--line`, `--accent`, `--focus`,
`--dark`), som hver peger på en rolle. Skal en ny farve bruges, tilføjes rollen
i blokken med tokenfilens værdi og i `KALIV_ROLES` i `tools/test_palette.py`.

Sitets egne navne erklæres ét sted: på `:root`, som `ALIAS_DECLARATIONS` i
testen siger. Peges et navn om et andet sted, flytter alle de regler, der
bruger det, uden at der står en farve nogen steder; derfor er listen lukket.

Hvor en regel står, afgør, om den gælder. Stylesheetet holder sig derfor til en
form, der kan læses: regler på øverste niveau eller direkte inde i `@media`,
intet indlejret, og `@media` som eneste at-regel. De få regler, der bærer en
påstand, står på lister i testen: reglerne for fokus (`FOCUS_RULES`, alle på
øverste niveau, og ingen anden regel må erklære `outline` eller `all`),
printreglen og hvert `!important` i filen (`IMPORTANT`). Et nyt navn, en ændret
fokusring eller et nyt `!important` skal skrives ind i listerne.

Print: en printer udelader baggrunde, og så ville den lyse tekst stå på hvidt
papir. `@media print` sætter derfor al tekst til `--kaliv-light-text` og
fjerner baggrunde. Det er den eneste lyse rolle i filen, og den må kun bruges
dér.

`tools/test_palette.py` læser tekst: rollernes værdier, at ingen regel nævner
en farve selv, hvor sitets egne navne erklæres, stylesheetets form, listerne
ovenfor, at skabelonerne ikke har `<style>` eller `style`-attributter, at
`theme-color` i skabeloner og manifest er `--kaliv-dark-canvas`, og at scripts
ikke sætter stil. Læseren i filen er den samme som i BodyRig og VoiceRig, ord
for ord. Den er ikke en browser; et navn, der først sættes sammen, når et
script kører, kan den ikke se.

`tools/check-palette.mjs` spørger Chrome om det, teksten ikke kan svare på:
om påstandene gælder på den byggede side. Siden står på den mørke bund,
primærknappen er guld, intet på skærmen er tegnet med printblækket, og i print
er al tekst blækket uden baggrund. Den køres af `tools/check-site.mjs` på alle
ti sider og kan køres alene med `node tools/check-palette.mjs`, når `_site/` er
bygget.

Fokusringen kan en beregnet stil ikke svare for: `outline` kan være ubrudt, tre
pixels bred og guld og alligevel ikke blive tegnet, fordi den er klippet,
dækket eller falmet. Derfor tager tjekket et billede af hvert element, der kan
få fokus, uden fokus og med, og sammenligner pixels dér, hvor ringen skal stå:
båndet omkring elementet, regnet ud fra dets boks, `outline-offset` og
`outline-width`. Mindst 60 % af de pixels skal have ændret sig med mindst 3:1
mod det, der stod der uden fokus. Der tælles og måles på de samme pixels, så en
ændring et andet sted omkring elementet ikke kan stå i stedet for en ring. På
de ti sider er det 170 elementer; laveste andel er 88 %.

Værdierne er en afskrift. Ændrer ModelRig en værdi, opdager testen det ikke.
Når tokenfilens genererede CSS ligger på ModelRigs `main`, hentes den ind
bundet til commit og SHA-256 (DDR-002, B2 trin 2).

Mærket er ModelRigs guld-ankh (`redesign-2026-08/assets/ankh_gold.png`),
skaleret til `kaliv-ankh-160.webp` og `kaliv-ankh-640.webp`. Ikonerne er
Android-appens ikon: `ic_launcher_background.png` og
`ic_launcher_foreground.png` fra `drawable-night-nodpi`, lagt sammen. De fire
almindelige ikoner er det midterste udsnit (72 af 108), som en launcher viser
det; det maskerbare ikon er hele fladen. Hero-billedet er uændret.

## Opdatér en dokumenteret status

1. Kontrollér seneste offentlige release og de relevante PR'er/commits på GitHub.
   `py tools\check-release.py` sammenligner release-versionen uden at skrive noget.
2. Ret `project.json`: `latest_release` for release, `updated` for datoen for den
   faktiske indholdsgennemgang, `source_snapshot.heads` for historiske commits og
   `v1_proofs` for dokumenterede beviser. Behold historiske testdatoer. Et merge
   eller en udgivelse ændrer ikke automatisk et bevis fra `open` til `closed`.
   Opdatér kun `v1` med en dokumenteret kørsel. Kontrollér de fire SHA’er og de syv
   resultater med tilhørende digest mod kilden. `unified.revision` følger den
   gennemgåede udviklingskode uafhængigt af udgivelsen.

   `updated` og `modified` er to forskellige datoer. `updated` siger, hvornår den
   dokumenterede status sidst er gennemgået; den står i "Gennemgået"-linjerne, i
   `llms.txt` og som `qualification_snapshot.reviewed`, og den flyttes kun, når
   gennemgangen er lavet. `modified` siger, hvornår de udgivne sider sidst er
   ændret; den står som `lastmod` i sitemappet og `dateModified` i sidernes
   JSON-LD, og den flyttes ved enhver ændring af indholdet, også en ny release.
   Buildet stopper, hvis `modified` er ældre end `updated` eller releasens dato.
3. Kør build og tests som vist øverst. Se både dansk og engelsk i den lokale
   forhåndsvisning, inklusive statuskort og metadata. Ret fælles statusformuleringer
   i `site_copy`, hvis de faktiske forhold kræver en ny tekst.
4. Opret en PR med kilderne til ændrede påstande. Produktindhold følger
   indholdsgodkendelsen i issue #6. Merge først, når CI og godkendelserne er på plads.
   Kontrollér derefter det publicerede `project.json` og de berørte sider.

## Ugentlig releasekontrol

`release-drift.yml` kører mandag kl. 07.20 UTC og kan startes manuelt i Actions.
Den kører også på main, når selve tjekket eller dets workflow ændres, så den
faktiske integration kontrolleres ved publicering af rettelser til tjekket.
Den opretter eller opdaterer en enkelt bot-opgave ved afvigelse. Gentagne kørsler
med samme afvigelse skriver ikke igen. Personers opgaver ændres ikke. En løst
opgave lukkes som del af den dokumenterede indholdsgennemgang.

Scriptet skriver som standard ikke til GitHub. `--write` kræver `GITHUB_TOKEN`
med adgang til issues i `GITHUB_REPOSITORY`. Workflowet giver kun sit isolerede
releasejob denne skriveret; PR-kontrollen har fortsat kun læseadgang. Ved API-fejl
fejler kørslen. Der er ingen automatisk opdatering af release, datoer eller beviser.
