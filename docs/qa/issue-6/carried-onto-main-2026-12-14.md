# kaliv.dk: kladden fra 17. november båret over på main

Dato: 14. december 2026. Grundlag: `01bfeed9b73198db314891ee1816a248ee58a2ab` på Ternedal/Kaliv (main efter #24, #25 og #26). Kilde: #22, commit `4d7a497d237ef46c3a24107590b24efe323fc700`.

Indholdet er den oprindelige kladdes. Dens egen note, `visitor-onboarding-2026-11-17.md`, står uændret ved siden af og beskriver hver tekstændring og dens kilder. Den note, `forside-da.jpg` og `rendered-html-patch.zip` er optegnelser fra 17. november: billedet viser den gamle palet, og HTML-patchen passer til buildet fra den dag, ikke til main.

Denne note siger kun, hvad der er gjort for at få kladden til at stå på main, og hvad der er tjekket igen.

## Hvad der er ændret i forhold til kladden

| Sted | I kladden | Her | Hvorfor |
|---|---|---|---|
| `project.json`, `updated` | 2026-11-17 | 2026-11-16 (uændret fra main) | Efter #26 er `updated` datoen for gennemgang af den dokumenterede status. Sidernes ændringsdato er `modified`. |
| `site.css`, tre nye regler | `#aebdd1`, `#e1e7f1`, `#a7c0ff` | `--kaliv-dark-muted`, `--kaliv-dark-text`, `--kaliv-dark-accent` | Efter #24 er hver farve en af Kalivs roller. De tre var blå toner fra den gamle palet. |
| `templates/privacy.html` | `theme-color` `#080c12`; `dateModified` fra `updated` | `#0B0A09`; `dateModified` fra `modified` | Samme regler som de øvrige sider. |
| `templates/sitemap.xml`, to nye linjer | `lastmod` fra `updated` | `lastmod` fra `modified` | Som de 14 andre. |
| `templates/index.html`, `templates/progress.html` | `theme-color` `#080c12`; `dateModified` fra `updated` | mains værdier; kladdens nye beskrivelser | Konflikt; begge sider af den er bevaret. |
| `templates/404.html`, `templates/offline.html` | ankh som dekorativt billede uden alt-tekst | kladdens valg | Konflikt med en alt-tekst, #24 rettede; kladdens løsning er den mest gennemtænkte. |
| `templates/download.html`, trin 3 i første start | én serverstart med `MODELRIG_HOST = "0.0.0.0"`, beskrevet som "tilgængelig på dit betroede lokalnet" | lokal start først, med `MODELRIG_HOST = "127.0.0.1"` sat udtrykkeligt; derefter start på netværket med forklaring af `0.0.0.0`, en firewall-regel, hvad reglen ikke gør, og tre punkter | Review 6327646250 og 6328180593; se afsnittet nedenfor. |
| Tests og tjek | 23 tests | 40 tests; privatlivssiden er med i de to datotests' lister og i `tools/check-palette.mjs`; en ny test holder trin 3 | main har fået flere tests siden. |

Alt andet i kladden er båret uændret over: de øvrige tekster, de to Android-optagelser, de to nye partials, ændringen af sprogredirect og CSP, og kladdens egne tests.

## Trin 3: hvad serveren lytter på (review 6327646250, 6328180593, 6330240426 og 6330798839)

Kladden startede serveren med `MODELRIG_HOST = "0.0.0.0"` og skrev, at det gjorde den tilgængelig på "dit betroede lokalnet".

**Første review (på `8be17e97`):** `0.0.0.0` binder alle IPv4-interfaces, ikke kun lokalnettet, og backend'en er ren HTTP. Trin 3 fik to starter, en lokal og en på netværket, og en firewall-regel før den anden.

**Andet review (på `159eb945`):** to steder lovede den nye tekst stadig mere, end kommandoerne holder.

1. Den lokale start udelod `MODELRIG_HOST` og sagde, at serveren så kun lytter på 127.0.0.1. Det er standarden, men en værdi, der allerede står i PowerShell-vinduet, eller en konfigurationsfil vinder over standarden. Den lokale start sætter nu `$env:MODELRIG_HOST = "127.0.0.1"` selv.
2. Teksten sagde, at firewall-reglen "kun tillader" adgang fra lokalnettet. Reglen er en tilladelse: den fjerner ingen anden regel, den forudsætter en aktiv firewall, der blokerer indgående forbindelser, og `LocalSubnet` er det subnet, riggen aktuelt er på, ikke ét bestemt hjemmenet. Teksten siger det nu, før starten på netværket.

**Tredje review (på `6c79f151`):** ét sted sendte teksten stadig læseren videre til en bredere tilladelse. Punktet "Spørger Windows Firewall alligevel om adgang, så tillad kun private netværk" bad læseren svare ja i en dialog, hvis regel ikke har grænserne fra reglen ovenfor. Punktet siger nu det modsatte: giv ikke adgang i dialogen. Det siger også, at et nej ikke er en vej udenom: det opretter blokeringsregler, som vinder over reglen.

**Fjerde review (på `33ac93e8`):** min rettelse efter tredje review gik for langt. Jeg lagde en fejlretning ind i punktet: to kommandoer, der listede programmets regler, et krav om, at reglen fra vejledningen skulle være programmets eneste, og `Remove-NetFirewallRule -DisplayName` til resten. Det var forkert på tre måder. `-DisplayName` er ikke entydig og tager jokertegn, og kommandoen var ikke bundet til programmet, så den kunne fjerne andre regler end dialogens. Kravet om én eneste regel passer ikke på en maskine, der har legitime regler i forvejen. Og opslaget læste den lokale politik (`PersistentStore`), ikke den samlede, gældende (`ActiveStore`), og viste hverken porte eller adresser. Alt det er taget ud. Punktet er igen ren tekst: giv ikke adgang, stop serveren, start den ikke på netværket igen, før netværkets profil og firewallens regler for programmet er undersøgt og årsagen rettet, og slet ikke regler for at komme videre. En førstegangsvejledning er ikke stedet for en reparationsvejledning til Windows Firewall.

Tredje reviews to bemærkninger uden for fundet er taget med:

- Porten havde samme fejl som adressen i andet review: standarden er 8080, men en konfigurationsfil eller `MODELRIG_PORT` i vinduet vinder over den, og firewall-reglen gælder kun port 8080. Begge starter sætter nu `$env:MODELRIG_PORT = "8080"`.
- Testen genkendte en serverstart på, at en kodeblok sluttede med programmets navn. En start med et argument eller en kommentar efter kunne slippe uden om. Nu tæller hver linje, der kører programmet, undtagen `-pair` og firewall-reglens `-Program`.

| Påstand i teksten | Kilde | |
|---|---|---|
| Med `MODELRIG_HOST` sat til 127.0.0.1 lytter serveren kun på riggen selv; ellers gælder en værdi fra vinduet eller en konfigurationsfil | ModelRig v2.0.21, `backend/internal/config/config.go`, `Load`: standard (`ServerHost: "127.0.0.1"`), derefter filen i `MODELRIG_CONFIG`, derefter miljøet sidst | holder |
| `-pair` og `http://localhost:8080` virker i begge opsætninger | `main.go`, `pairServerBaseURL`: en wildcard-binding nås over loopback | holder |
| Undgå at gøre den ukrypterede backend tilgængelig fra internettet | `deploy/README.md`, "Remote access" | holder |
| Windows Firewall blokerer som standard indgående forbindelser, medmindre en regel tillader dem | Microsoft Learn, "Windows Firewall rules" | holder |
| Reglen gælder kun, mens profilen er aktiv; `LocalSubnet` er maskiner på samme subnet som computeren | Microsoft Learn, `New-NetFirewallRule` (`-Profile`, eksempel 3) | holder |
| Opret reglen før første start; uden en regel spørger Windows, og et nej opretter blokeringsregler, som vinder over tilladelser | Microsoft Learn, "Windows Firewall rules" | fulgt i rækkefølgen |
| Porten skal sættes ved hver start; ellers gælder en værdi fra vinduet eller en konfigurationsfil | ModelRig v2.0.21, `config.go`, `Load`: standard (`ServerPort: 8080`), derefter filens port, derefter `MODELRIG_PORT` sidst | holder |
| Reglen for TCP 8080 dækker det, serveren lytter på | v2.0.21, `backend/cmd/modelrig-server/main.go`: `httpServer.ListenAndServe()`; ingen UDP-lytter i `backend/` | holder |
| Dialogen vises, når ingen aktiv regel tillader programmet | Microsoft Learn, "Windows Firewall rules": dialogen kommer, når der ikke er en aktiv program- eller administratordefineret tilladelse | holder |
| Et nej, eller at lukke dialogen, opretter blokeringsregler, og en blokering vinder over reglen | samme side: nej eller annuller opretter blokeringsregler, typisk én for TCP og én for UDP; eksplicitte blokeringer går forud for tilladelser | holder |
| Et ja opretter en ny tilladelse; gå ikke ud fra, at den er begrænset til port 8080 eller subnettet | Siden siger ikke, hvad et ja opretter, eller hvor bredt. Derfor står det som et forbehold og ikke som en påstand om reglens omfang | forbehold, ikke kilde |
| Typisk står netværket ikke som privat, reglen blev ikke oprettet, eller programmet ligger et andet sted | Udledt af reglen selv: den gælder kun profilen Private og kun programmet på den fulde sti | udledt |

Vejledningen indeholder nu én firewall-kommando, reglen selv. Den lister, ændrer og fjerner ingen regler.

Samme side siger, at en bruger, der ikke er lokal administrator, får blokeringsregler, uanset hvad der svares. Vejledningen nævner det ikke særskilt.

Vejledningen binder ikke serveren til riggens egen LAN-adresse. Det ville være snævrere, men så når hverken `-pair` i et nyt vindue eller `http://localhost:8080` serveren, medmindre adressen også sættes dér, og det er en fælde i en førstegangsvejledning. Andet review var enigt.

`test_first_run_guide_says_what_listening_on_the_network_exposes` holder afsnittet på dansk og engelsk:

- en linje i en kodeblok, der nævner serverprogrammet, er præcis én af tre: en start, parringskommandoen eller reglens `-Program`; en linje, der nævner adressen eller porten, er præcis én af de tre tildelinger. Der er to starter, og `MODELRIG_HOST` og `MODELRIG_PORT` er sat før hver i samme blok; den første er 127.0.0.1, den anden og sidste 0.0.0.0, begge på port 8080. Det lukker de tre veje uden om, fjerde review nævnte (`-pair` i en kommentar, en kodeblok med attributter, andre store og små bogstaver eller mellemrum), uden at testen bliver en PowerShell-parser;
- hele firewall-kommandoen står som én kommando, og den er sidens eneste firewall-kommando: ingen `Remove-`, `Set-`, `Disable-` eller `Get-NetFirewall…`, og ingen `netsh`;
- punktet om dialogen siger "giv ikke adgang dér", har forbeholdet om et ja, følgen af et nej, stop-sætningen og advarslen mod at slette regler; "tillad kun private netværk", kravet om én eneste regel og "Fjern regler" fra de reviewede heads er der ikke;
- rækkefølgen er lokal start, hvad `0.0.0.0` dækker, reglen, hvad reglen ikke gør, og først så starten på netværket;
- de fire forbehold om reglen og forbeholdet om offentlige netværk er der, og de tre formuleringer fra de reviewede heads, der lovede for meget, er der ikke.

77 måder at svække afsnittet på fanges alle. Mod `159eb945`, `6c79f151` og `33ac93e8` fejler testen.

En test kan holde bestemte sætninger fast. Den kan ikke afgøre, om en ny formulering lover for meget; det er stadig en læsers arbejde.

Firewall-kommandoen er skrevet efter Microsofts dokumentation. Den er ikke kørt på en Windows-maskine, og dialogen er ikke set på Windows 11: hvad den spørger om, og hvilke regler et ja opretter, er ikke prøvet.

## Tjekket igen mod ModelRig v2.0.21

Kladden blev verificeret mod v2.0.20. Sitet står nu på v2.0.21, og privatlivssiden siger selv "Beskriver v2.0.21". Hver kilde er derfor slået op igen på tagget `v2.0.21` (`10e11594bfab0a48070dcf62b6318ecafbdb2c4c`).

| Påstand på sitet | Kilde på v2.0.21 | Resultat |
|---|---|---|
| Android 8.0 eller nyere | `android/app/build.gradle.kts`: `minSdk = 26` | holder |
| Android: chatdatabase og indstillinger er undtaget fra cloud-backup og overførsel | `res/xml/backup_rules.xml` og `backup_rules_legacy.xml`: `modelrig.db` og `modelrig.xml` er udeladt i begge | holder |
| Windows: `modelrig.db` i `.modelrig` under brugermappen | `DesktopChatDb.kt` | holder |
| Workerens data i `%LOCALAPPDATA%\Kaliv` eller `~/.local/share/kaliv` | `worker/app/paths.py` (uændret siden v2.0.20) | holder |
| Cloud-chat sender den aktuelle besked og systeminstruktioner; tidligere ture bliver lokale | `CloudClient.kt` (`cloudTurnMessages`), `ChatRouter.kt`, `SECURITY.md`, punkt D5 | holder |
| Automatisk skift til cloud er et særskilt tilvalg, slået fra som standard | `SECURITY.md`, punkt D4b; `ChatRouter.kt`: `autoFallback: Boolean = false`; ModelRig #2576 beskriver det samme | holder |
| Værktøjsresultater om riggen kan nå en cloud-model; dokumentnavne blokeres ikke som standard; RAG har eget tilvalg | `SECURITY.md`, "Cloud-read egress" og D4a (uændret siden v2.0.20) | holder |
| Tale: genkendelse og syntese på riggen; en valgt cloud-model får transskriptionen af det aktuelle spørgsmål | `worker/app/voice_pipeline.py` (uændret) | holder |
| Server og worker findes som færdige Windows-programmer | releasens filer: `modelrig-server-windows-x64.exe`, `modelrig-worker-windows-x64.exe` | holder |
| Kommandoerne i de fem trin | `MODELRIG_GEN_MODEL` (`worker/README.md`), `MODELRIG_HOST` og `-pair` (`backend/cmd/modelrig-server/main.go`), port 8080 (`deploy/README.md`), `nomic-embed-text` (`worker/app/ollama_client.py`), `qwen3:8b` som fallback (`MODELS.md`) | findes alle på tagget |
| Java 21 | `desktop/README.md` (uændret): JDK 21 | holder |
| Ingen offentlig VR-APK i udgivelsen | releasens ni filer | holder |
| De to Android-optagelser er UI-testenes | begge PNG-filer er byte-identiske på v2.0.20 og v2.0.21 | holder |
| Opdateringer tilbydes; brugeren starter og bekræfter selv | `AppUi.kt`: `availableUpdate`, `startUpdateDownload` | holder |

ModelRig v2.0.21 har fået en egress-lås for Ollama. Den er slået fra i udgivelsen, så sidens beskrivelse af standardopførslen er den samme. Siden nævner ikke låsen.

## Afklaringer til Anders

De tre første er kladdens egne og står stadig åbne. De to sidste er nye.

1. **Hardware:** hvilket standardsetup vil du stå inde for, og er det afprøvet uden GPU? Siden siger i dag, at et minimum ikke er fastlagt.
2. **Skærmbilleder:** de to Android-billeder er UI-testenes, mærket som testdata. Optagelser fra Windows-klienten og Kaliv VR mangler.
3. **Kontakt:** footeren peger på GitHub Issues i Ternedal/Kaliv. Det er et kladdevalg.
4. **Statusordene:** VR går fra "Udviklet" til "Under udvikling", og Hub fra "Under afprøvning" til "Under udvikling". "0/4 beviser lukket" bliver "V1-kriterier: 0 af 4 bekræftet". Det er ordlyd, ikke nye fakta, men det er dig, der står inde for den.
5. **Gennemgået-datoen:** `updated` er ikke flyttet. Ser du din godkendelse af disse tekster som gennemgangen af den dokumenterede status, er det én linje at flytte den til den dag.

## Validering

- 40 Python-tests består (37 på main, kladdens to og én ny for trin 3).
- `node tools/check-site.mjs` lokalt med CI's pakkeversioner: ingen fejl. Det dækker kladdens egne tjek (forsidens svar over folden, sprog, CSP, offline) og mains (farver og fokusringe på ti sider, 170 elementer, laveste andel af ringen tegnet 88 %).
- De 14 mutationer mod adskillelsen af de to datoer fanges alle på den flettede gren.
- Set i headless Chrome på 1280 og 390 px: forside, downloadsidens krav og fem trin, privatlivssiden og statussiden. Billederne `2026-12-14-*.jpg` ligger her.
- Kommandoerne i de fem trin er tjekket mod kildekoden. De er ikke kørt på en ny Windows-maskine, hverken i kladden eller her.
- Ikke set på Windows eller en rigtig telefon.
