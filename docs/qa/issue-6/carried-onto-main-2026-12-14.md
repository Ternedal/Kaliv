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
| Tests og tjek | 23 tests | 39 tests; privatlivssiden er med i de to datotests' lister og i `tools/check-palette.mjs` | main har fået flere tests siden. |

Alt andet i kladden er båret uændret over: teksterne, de to Android-optagelser, de to nye partials, ændringen af sprogredirect og CSP, og kladdens egne tests.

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

- 39 Python-tests består (37 på main plus kladdens to).
- `node tools/check-site.mjs` lokalt med CI's pakkeversioner: ingen fejl. Det dækker kladdens egne tjek (forsidens svar over folden, sprog, CSP, offline) og mains (farver og fokusringe på ti sider, 170 elementer, laveste andel af ringen tegnet 88 %).
- De 14 mutationer mod adskillelsen af de to datoer fanges alle på den flettede gren.
- Set i headless Chrome på 1280 og 390 px: forside, downloadsidens krav og fem trin, privatlivssiden og statussiden. Billederne `2026-12-14-*.jpg` ligger her.
- Kommandoerne i de fem trin er tjekket mod kildekoden. De er ikke kørt på en ny Windows-maskine, hverken i kladden eller her.
- Ikke set på Windows eller en rigtig telefon.
