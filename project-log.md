## Projektöversikt

GitHub-sida/statisk webbsida för färjetidtabeller till och från Sverige. Huvudfilerna är `index.html`, `farjor.html` och `farjor_data.json`. Fartygsnamn kommer dels från statiska fält i JSON, dels från `fartyg_datum` som uppdateras av `update_fartyg.py`.

## Aktuell status

**Stående användarbeslut 2026-10-21:** Live-/datumtabeller prioriteras i största möjliga mån. Blockerade källor ska fortsatt felsökas och alternativa fungerande lösningar eftersträvas. Reservscheman avslutar inte en öppen liveuppgift. Viking Line var avstängd i senaste fullkörningen och är därför inte nyverifierad där; TT-Line/Finnlines senaste anrop nekades, men alla alternativa lösningar är inte uttömda. Se AGENTS.md.

**2026-10-21 – klart:** revision av tidtabellsbortfall, källor och automatisk kontroll. 67/67 registrerade ruttriktningar publiceras i kandidatdata; 18 661 avgångsinstanser i perioden 2026-09-21–2027-01-21. 36 regressionstester passerar utan överhoppning, liksom rutttäckning, JavaScript och datahälsa (två redovisade källvarningar).

Polferries datumimport omfattar nu samtliga fyra ruttpar. Eckerö, Wasaline, Finnlines och TT-Line har rättade verifierade reservscheman; Sundbussernes saknade 18:30-turer mån–tors är återlagda. Primärkälla väljs per rutt/datum, cache bevaras vid nätfel och officiellt tomma datum återskapar inte fallbackturer.

Huvudrapport: [docs/farjelinjer-kallor.md](docs/farjelinjer-kallor.md). Daterad innehållsrevision: [docs/kallrevision-2026-10-21.md](docs/kallrevision-2026-10-21.md). Drift/körschema: [docs/drift-och-lankkontroll.md](docs/drift-och-lankkontroll.md). Kontrolltider hämtas från verkliga länk-/API-försök, inte rapportgenerering.

Timvis uppdatering och daglig backfill har nu kvalitetsgrind. Ny daglig felsökning 05:45 UTC kontrollerar länkar och publicerad sida, återhämtar data och kan rätta snävt verifierade permanenta omdirigeringar. Alla skrivjobb delar kö.

## Senaste ändringar

- 2027-01-01: TT-Line sparad tidtabell förnyad (schemalagd körning) från Mac-exporten 2027-01-01 (3 delar, SHA-256 ba725a71… stämde): 1 404 avgångar (förut 1 317), 2027-01-01–2027-04-04. Per riktning: Travemünde→Trelleborg 280, Trelleborg→Travemünde 251, Rostock→Trelleborg 263, Trelleborg→Rostock 253, Świnoujście→Trelleborg 159, Trelleborg→Świnoujście 158, Travemünde→Karlshamn 13, Karlshamn→Travemünde 15, Rostock→Karlshamn 12. `check_route_coverage.py`: OK.

- 2026-12-17: Integritet för besökare. `<meta name="referrer" content="no-referrer">` i index.html och farjor.html, så länkade sajter inte ser att besökare kommer från sidan. SheetJS 0.18.5 ligger nu lokalt i `vendor/` (byte för byte samma som cdnjs, sha256 c9506197…; licens i `vendor/xlsx-LICENSE`) i stället för att laddas från cdnjs.cloudflare.com. Kontrollerat i headless Chromium: XLSX-export fungerar, inga JS-fel, 94 tester passerar. Därefter (Janes beslut): webbläsaranropen till Viking Lines och DFDS API:er borttagna (de avslöjade besökarnas IP och sidans ursprung för rederierna; DFDS-anropen blockerades dessutom av CORS). Fartygsnamn kommer nu bara från farjor_data.json. Allmän syftestext inlagd i "Om sidan". Kontrollerat i headless Chromium på desktop och mobil: inga externa anrop vid sidladdning eller datumbyte, inga JS-fel, Viking-rader visar fartyg.

- 2026-12-16 (natt): TT-Line-förnyelse schemalagd i två steg: Mac-uppgift (inbyggd webbläsare, export till Dropbox) och molnuppgift (bygger och pushar), den 1:a och 15:e. Beskrivning av överföringen webbläsare → molnmiljö (kompakt form, delar, SHA-256) inlagd i `docs/ttline-snapshot.md`. `ttline_export_rebuild.py` inlagt (testat: rundresa export → kompakt text i 3 delar → export ger identisk JSON; fel SHA-256, fel delordning, okänd fartygskod och saknad del stoppar; `!KOD=Namn` fungerar).
  - TT-Line sparad tidtabell förnyad från Mac-exporten 2026-12-16 (~22:55 UTC): 1 317 avgångar (förut 1 289), 2026-12-16–2027-03-19. Per riktning: Travemünde→Trelleborg 260, Trelleborg→Travemünde 234, Rostock→Trelleborg 250, Trelleborg→Rostock 242, Świnoujście→Trelleborg 148, Trelleborg→Świnoujście 147, Travemünde→Karlshamn 12, Karlshamn→Travemünde 13, Rostock→Karlshamn 11.

- 2026-12-16 (sent): Åtgärder efter månadskollens testkörning (Jane bad om rättning och direkt publicering).
  - **DFDS Karlshamn–Klaipėda reservschema:** de gamla raderna (19:00 från Karlshamn, 21:00 från Klaipėda, varje dag) stämde varken med DFDS PDF Schedule-KLJ-KAN-2026 eller med DFDS API. Ersatta med veckomönstret som återkommer i DFDS API för 30/11 2026–23/1 2027 (9 avgångar per vecka och riktning, ingen avgång fredagar från Klaipėda), se `DFDS_ROUTE_TIMETABLES` i `verified_schema_overrides.py`. PDF:en har samma mönster men delvis äldre tider och fartyg (Optima Seaways i stället för Ciudad de Valencia), så API-mönstret valdes (Janes beslut). Raderna används bara efter API:ts horisont och är märkta preliminära (`preliminar` i veckoschemat räknas i `meta.preliminara_avgangar`). Länk: DFDS ruttsida för Klaipėda–Karlshamn. Öppet: byt till DFDS 2027-tidtabell när den publiceras.
  - **TT-Line sparad tidtabell:** raderna från `data/ttline_snapshot.json` fick `is_live: true` som standard. Nu `is_live: false`. Påverkar inte sidans visning (flaggan används bara i datan). TT-Line live är fortfarande öppen: Cloudflare-utmaningen kringgås inte; en godkänd åtkomstväg (t.ex. fråga TT-Line Freight) behövs.

- 2026-12-16 (kväll): Luckvarningen omfattar nu alla luckor, inte bara när en linjes data tar slut (Jane ville bli uppmärksammad på glapp). En lucka är en period utan avgångar som är minst 7 dagar och minst 2,5 gånger linjens vanliga avstånd mellan avgångsdagar, i början (t.ex. TT-Line Trelleborg–Travemünde före 12/12), mitt i (Eckerö 7–28/1) eller slutet av datan (Polferries Gdańsk–Karlshamn efter 10/1). Gul ruta ovanför tabellen för luckor i vald period och urval, och nytt sidopanelkort "Luckor i tidtabellerna" med alla luckor från idag, sorterat per rederi. Texten säger att det kan vara uppehåll (jul, varvsbesök) eller opublicerad tidtabell.

- 2026-12-16: Översyn (Jane bad om översyn, rättning och publicering utan förhandsfråga).
  - **Stena Line:** Stena Freight-svaret innehöll hela fönstret (t.ex. 842 rader för Göteborg–Frederikshavn), men allt efter ca 24/12 föll bort, så Göteborg–Frederikshavn och Karlskrona–Gdynia saknade avgångar efter jul. Orsak (verifierad i Actions-loggen 2026-12-16 04:12 UTC): en dag utan trafik visas som en enda cell "No Sailings this day", vilket sköt alla följande celler ett steg så att avgångstiden hamnade i fel kolumn och raderna kastades. Tolkningen delar nu cellerna per datum och hoppar över sådana dagar. Fartygsfiltret gäller bara Trelleborg–Rostock (TT-Lines avgångar ska bort där); övriga rutter loggar okända fartyg. Loggen visar antal behållna/bortfiltrerade rader och datumspann per rutt. Första körningen med enbart filterändringen stoppades korrekt av kvalitetsgrinden (200 ogiltiga Stena-rader, inget publicerades).
  - **Täckningens längd:** DFDS och Stena räknar täckning från idag till sista avgång före första uppehåll på minst 10 dagar (`route_registry.dense_coverage_period`; 7 dagar skar av vid juluppehållen). Första versionen räknade från fönstrets början till sista avgång, vilket tog bort cachade passerade DFDS-rader och glesa framtida dagar (t.ex. Klaipėda–Karlshamn 11–25/1). 39 cachade DFDS-rader återställdes från körningen 04:00 UTC och den för breda sparade täckningen för DFDS/Stena rensades ur `meta.source_coverage`.
  - **Granskade tapp:** `docs/godkanda-tapp.json` listar avsiktliga minskningar per linje med skäl och giltighetsdatum. Hälsokontrollen gör då varning i stället för fel. Används för DFDS-rättningen nedan (giltig 16–18/12 2026).
  - **Stena/DFDS täckning:** båda källorna registrerar nu täckning t.o.m. sista publicerade avgång per riktning. Dagar utan avgång inom den perioden fylls inte längre från veckoschemat. Rättar påhittade DFDS-avgångar Karlshamn–Klaipėda 24–27/12, 31/12–1/1 och Klaipėda–Karlshamn 23–26/12, 30/12–1/1, 8/1 (kontrollerat mot DFDS XMAS-NY-KLJ-KAN-2026-UPDATED.pdf).
  - **Göteborg→Kiel reservschema:** 18:45 tis–lör (gällde före 1/5 2026) ersatt med 17:45 alla dagar. Stena Freight visar 17:45 dagligen 16/11–24/12 i båda riktningarna; Port of Kiel anger daglig 17:45 från 1/5 2026.
  - **TT-Line reservscheman Świnoujście och Karlshamn:** 2026-PDF:erna avvek från livetidtabellen i december. Ersatta med standardtidtabell 2027 v.3–12 (3.-timetable_standard_2027_w.3_ts.pdf och 8.-timetable_standard_2027_w.3_sc.pdf), giltiga 18/1–28/3 2027. Tiderna stämmer med den sparade livetidtabellen alla veckor 3–10. TT-Line är därmed inte längre "preliminär".
  - **Luckvarning:** sidan visar en gul ruta ovanför tabellen när en linje i urvalet saknar avgångar mer än en vecka före periodens slut (t.ex. Polferries Gdańsk–Karlshamn, vars officiella tabell slutar 10/1 2027). Hälsokontrollen varnar på samma sätt för aktiva linjer vars data tar slut inom 28 dagar.
  - **Workflows:** två timkörningar blev röda 15/12 när de väntat i kö bakom en annan körning och sedan pushade från gammal commit. Checkout hämtar nu senaste main när jobbet startar; en avvisad push i timkörningen ger varning i stället för fel (nästa körning hämtar om allt).
  - Öppet: Molslinjens katalog (Bornholmslinjen, Øresundslinjen) ger bara 1–2 dagar framåt; DFDS 2027-PDF:er för Göteborg–Ghent och Klaipėda–Karlshamn saknas (DFDS-raderna efter API:ts horisont är fortfarande preliminära); Trelleborg–Travemünde 12/11–11/12 (passerat) saknas fortfarande.

- 2026-12-12: Åtgärder efter månadsgranskningen 2026-12-11 (Jane godkände direkt driftsättning av verifierade fixar).
  - **Viking Line:** Protheus-API:t svarar 200 från GitHub Actions (diagnoskörning 2026-12-12) och stämmer med vikingline.se, inklusive julkryssningar (24/12 14:00), Cinderellas underhåll 7–27/1, Gabriella på Åbolinjen 27/1–18/2 och ändringar i mars. API:t är nu primärkälla igen (`viking_line_scraper.fetch_all`, kan stängas av med `FERRY_DISABLE_VIKING_API=1`). Turer med `availability: OTHER` (julkryssningar, underhållsdagar) tas bort; varje svarsdag registreras som täckt så veckoschemat inte fyller i inställda dagar. Länkar går till de officiella tidtabellssidorna.
  - **Viking reservschema rättat** mot vikingline.se (01.10.2026–21.06.2027): Stockholm 16:00 → Helsingfors 10:10 (var 09:15), Helsingfors 17:00 → Stockholm 10:10 (var 17:15 → 10:00), Åbo 08:45 → Stockholm 18:55 (var "ca 19:30"). Åbo–Stockholm hänvisar nu till vikingline.se i stället för en tysk blogg. Granskningens 16:30 gällde hösttidtabellen (från 8/8 2027), inte december.
  - **TT-Line:** HTML-sidorna ger 403 med Cloudflare-utmaning från GitHub Actions; PDF:erna ger 200. Utmaningen kringgås inte. Officiella livetidtabellen hämtades i vanlig webbläsare för alla nio riktningar 2026-12-12–2027-03-13 (1 289 avgångar) till `data/ttline_snapshot.json`. Den används bara när liveanropet ger 0 rader, med etikett "TT-Line tidtabell (hämtad …)". Rättar stora fel: t.ex. visades tre Trelleborg–Travemünde-avgångar 24/12 och 31/12 trots att inga går, och veckoschemat avvek från livetidtabellen på över hälften av avgångarna. Förnyelse: docs/ttline-snapshot.md; hälsokontrollen varnar efter 21 dagar.
  - **Trelleborg–Travemünde reservschema:** 2026-PDF:en var en sommartidtabell (v.28–33). Standardtidtabellen för v.35–51 finns inte längre som PDF och v.52–2 är helgtidtabell. Ersatt med TT-Lines Standard Timetable 2027 v.3–12 (giltig 2027-01-18–2027-03-28). Före 2027-01-18 finns ingen reserv; den sparade tidtabellen täcker perioden. Passerade dagar 12/11–11/12 saknar därför Trelleborg–Travemünde.
  - Öppet: TT-Line live (godkänd åtkomstväg saknas), Świnoujście- och Karlshamn-reservscheman bygger fortfarande på 2026 års PDF:er.

- 2026-12-11 (kväll): Polferries inställda avgångar. Månadstabellerna på polferries.com visar bara planerade turer; inställda turer (t.ex. storm 11–13/12: Copernicus, Wawel, Nova Star, Skania) publiceras i varningsrutan "polferries-alert" på startsidorna polferries.com och polferries.se. `polferries_scraper.fetch_cancellation_notices` läser båda, `parse_cancellation_notice` tolkar datum, avgångshamn och tid per stycke (oberoende av språk; "18.00" tolkas som tid), och `apply_cancellations` märker matchande tabellrader "Inställd". Nya rader skapas aldrig; omatchade meddelanden loggas som varning. Rutornas text loggas i Actions-loggen för felsökning. Jane upptäckte bristen; samtliga sju avgångar visades tidigare som ordinarie.

- 2026-12-11: Inställda avgångar visas nu i stället för att försvinna (användarbeslut samma dag).
  - Datan: avgångar som rederiet anger som inställda ligger kvar med `status: "Inställd"` och en trafikkommentar. Color Line (`CANCELLED` i API:t) och Finnlines ("Timetable changes") togs tidigare bort och märks nu i stället. Stena Line, DFDS och TT-Line skickar egna statustexter; `schedule_instances.normalize_status` översätter cancel/inställd/aflyst/innstilt till "Inställd" och delay/försenad till "Försenad". Andra värden (t.ex. Stenas "Arrived") behålls oförändrade. Okända Color Line-statusar hoppas fortfarande över, nu med varning i loggen.
  - Sidan: inställd rad har ljusröd bakgrund, överstrukna tider, hamnar, fartyg och överfart samt röd etikett "Inställd" under den markerade tiden. "Försenad" får gul etikett. Antalet visar "varav N inställda". Ny kryssruta "Dölj inställda avgångar" (standard av, adress `installda=0`) med filteretikett. Excel-exporten har kolumnen Status och en rad om inställda i urvalshuvudet.
  - Begränsningar: Polferries tomma celler/"–" tolkas fortfarande som ingen avgång (betydelsen av "–" är inte verifierad mot källan, polferries.com nås inte från molnmiljön). Tallink, Molslinjen och veckoschema-linjer (Viking Line, Eckerö, Wasaline, Sundbusserne, TT-Line reserv) publicerar ingen inställd-information. Stena/DFDS/Tallink/Molslinjen saknar dagstäckning, så en helt utebliven dag behåller senast hämtade rader. Ingen verklig Stena/DFDS-text för inställd tur har observerats ännu.
  - Verifiering: 69 tester (nya `tests/test_cancelled.py` och frontendtester), offline-körning av `update_fartyg.py` med simulerade inställda Color Line/Finnlines/Stena-turer (alla tre blev en rad var med status Inställd, även i `avgangar_datum`), `check_route_coverage.py` OK och `check_site_health.py` 0 fel. Headless Chrome mot riktig data med injicerade statusar, desktop och mobil.

- 2026-12-08 (gren `filter-period-colorline`): Nytt urvalsgränssnitt enligt användarbeslut samma dag (mockuper i designfilen "Färjor Sverige – filter och Color Line").
  - Period från–till med snabbval (Idag, Imorgon, Denna vecka, Nästa 7 dagar), begränsad till publiceringsfönstret. Flera dagar visas med en rubrik per dag.
  - Riktning som tre kryssrutor: Avgår mot Sverige (standard), Ankommer till Sverige, Avgår från Sverige. Minst en måste vara ikryssad. Ankommer + Avgår från motsvarar tidigare "In & Ut". En avgång visas en gång även om den matchar flera val.
  - Filter i sidopanelen med antal per val: rederi, avgångshamn, ankomsthamn, trafiktyp och datakälla, plus fritextsök. "Dölj kortlinjer" är en kryssruta (standard på); ett uttryckligt val av en kortlinje visar den ändå. Valda filter visas som etiketter ovanför tabellen.
  - Listan uppdateras direkt; knappen "Visa vald lista" är borttagen. Urvalet sparas i adressfältet (`?fran=…&till=…&r=mot,ank&rederi=…|…&ank=…`) och kan kopieras som länk.
  - En export, "Exportera vald lista till Excel", ersätter detaljerad export och checklista. Överst står riktning, period, filter, antal och exporttid; varje rad har avgångs- och ankomstdatum. Autofilter på rubrikraden (frysta rader stöds inte av SheetJS CE).
  - Högst 3 000 rader visas i tabellen; exporten innehåller alla.
- 2026-12-08: Color Line Strömstad ↔ Sandefjord är nu datumkälla (`colorline_scraper.py`). colorline.se/tidtabeller läser `https://www.colorline.com/api/sailings/timetables?from=SMD&to=SAD&date=…`, som svarar per datum till `maxDate` (2027-04-30) och visar helgavvikelser (24/12 inga avgångar, 25/12 en per riktning, nyårsafton 19:00/23:30). Verifierat mot sidans egen tidtabell. Ingen veckofallback: rutten är aktiv men inte obligatorisk i täckningskontrollen, och sidan visar Color Line under "Inte med i listan · endast länk" i rederiöversikten när perioden saknar avgångar. Inställda avgångar publiceras inte; kontrollerade dagar registreras som täckning.
- 2026-12-08: Hamnnamn normaliseras (`route_registry.normalize_port`, även i frontend). Stena Freight anger numera `Gothenburg Masthugget`/`Gothenburg Majnabbe`, vilket gav dubbla rader i publicerad data (t.ex. Frederikshavn ↔ Göteborg 328 rader i stället för 164). Hämtade och cachade avgångar normaliseras och dubbletter tas bort (`dedupe_instances`).
- 2026-12-08: 60 tester passerar (nya: `tests/test_colorline.py`, fyra frontendtester för urval, adress och export). Webbläsartest i headless Chrome mot offline-simulerad data: 31 av 31 kontroller.

- 2026-12-08: Daglig hälsokontroll (`site-health.yml`): blockerade livekällor ger nu GitHub-varning i stället för fel (arbetsflödet var rött varje dag sedan 2026-10-23 enbart p.g.a. Finnlines/TT-Line 403, trots godkänd publiceringsgrind och 0 fel på publicerad sida). Trasiga länkar och fel på publicerad sida fäller fortfarande körningen. `docs/site-health-checks.json` committas nu också (låg kvar från 2026-10-21 eftersom den bara sparades som artefakt). Livekällorna står kvar som öppna punkter.

- 2026-12-08: Finnlines återställd som datumkälla utan GraphQL-API:t (403 WAF från GitHub Actions sedan oktober).
  - Ny primärkälla för `Kapellskär ↔ Naantali` och `Malmö ↔ Travemünde`: officiella ruttsidor (veckotidtabell i HTML, giltig t.o.m. 23.12.2027 enligt Kapellskär-sidan) kombinerade med de officiella sidorna "Timetable changes". Resultatet är `date_table`-rader med täckning, så inställda dagar återskapas inte från veckoschemat.
  - Rättar faktiska fel på sajten: t.ex. visades Malmö 16:00 9.12–10.1, Travemünde 03:00 10.12–11.1 (mån–lör) och samtliga Malmö–Travemünde-avgångar 24/25/31.12 trots att de är inställda; Kapellskär saknar morgonavgångar 26.12–6.1 och Naantali kvällsavgångar 26.12–4.1.
  - Försiktig tolkning: okänd ändringstext eller ofullständig tabell gör att rutten inte importeras (veckoschemat ligger då kvar). Angiven tid som inte finns i ordinarie tidtabell den dagen (t.ex. Naantali "10:45 or 22:45" en dag med 10:00) ställer in avgången under samma dygnshalva; "24.12 15:00 Christmas Cruise. No route departure" ställer därmed in kvällsavgången 22:45. Temakryssningar "not available for regular bookings" tas bort som ordinarie avgång.
  - Ruttsidorna anger inte fartyg; fartyg saknades redan tidigare för dessa rader. `Malmö ↔ Świnoujście` ligger kvar på veckoschema (ingen ändringssida hittad).
  - GraphQL-koden ligger kvar som `fetch_graphql_all` för felsökning. Finnlines livepunkt i AGENTS.md kan anses löst för datumtabell men inte för fartygsnamn.
- 2026-12-08: Avgångar från veckoschema som bygger på en årsbunden PDF (t.ex. TT-Line `standard-timetable-2026_*.pdf`, DFDS `...-2026.pdf`) men ligger ett senare år märks nu `preliminar` med anmärkning på sajten; antal per rederi i `meta.preliminara_avgangar` (första körningen: TT-Line 637, DFDS 166). Ersätt med 2027 års tidtabeller när de publiceras. TT-Lines liveanrop nekas fortfarande (403 på CSRF-sidan) – öppen punkt.
- 2026-12-08: 47 tester passerar (nya: `tests/test_finnlines.py`, `tests/test_preliminary.py`), rutttäckning OK, hälsokontroll 0 fel.

- 2026-10-21: Sparade användarens prioritering av livekällor i AGENTS.md, driftbeskrivning och logg. Daglig kontroll återprovar nu importer även vid kvarstående livefel, och håller avstängda/otillgängliga källor öppna separat från reservdatans publiceringsgrind. 39 tester passerar; aktuell bedömning identifierar Viking Line, Finnlines och TT-Line som öppna. Ingen ny fungerande livehämtning har påståtts eller verifierats i denna ändring.

- 2026-10-21 22:50: Publicering och schemalagd felsökning verifierade i drift. Provkörningen visade en permanent redirect till Wallenius-SOL:s sida under uppbyggnad i äldre oanvänt intervallunderlag. Autoersättningen återförd med bibehållen proveniens; sådana mål markeras nu för manuell granskning och får aldrig automatisk rättning. Separat regressionstest tillagt. JSON-format behålls kompakt vid länkrättning.

- 2026-10-21: Slutförd innehålls- och driftrevision med tre subagenter.
  - Rättade global källfiltrering, gammal cache vid ändrade avgångstider, datumöverskridande ankomstgissning, begränsade Mols-svar och persistens för verifierade tomma datum.
  - Rättade Polferries flikparser/årsskifte, Gdańsk-rutter, fartygskoder; periodbundna Eckerö/Wasaline- och TT-reserver, Finnlines ankomster samt Sundbussernes sena turer.
  - Rättade POLSCA/VesselFinder-länkar, frontendladdning och visning av okänd ankomst. Cache/hämttid syns i avgångens info; datum utanför publicerad period ger tydlig information.
  - Införde daglig länk-/driftkontroll, automatisk säker återhämtning, publiceringsgrindar och löpande källrapport. 74 aktuella URL:er kontrollerade, inga bekräftade 404/410.
  - Validerat: 36/36 tester, Python/JavaScript, 67/67 riktningar och datahälsa. Finnlines/TT-Line redovisas som begränsningar; inga påhittade avgångar eller källbyten.

- 2026-10-21: Revision av bortfall, källor och driftkontroll påbörjad (slutförd ovan).
  - Bekräftat datumövergripande källfilter, Polferries parserfel för tvåsiffriga tabellavsnitt och utgången Gdańsk–Karlshamn-import.
  - Tre subagenter granskar datakedjan, officiella källor och övervakningen; huvudagenten granskar frontend och samordnar verifiering/publicering.
  - Timuppdateringarna kör men saknar kvalitetsgrind. Finnlines och TT-Line ger 403 i GitHub Actions; reservscheman och tydlig källstatus behövs.

- 2026-07-17: Tog bort den GitHub-baserade felsanmälan.
  - Rensade [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) från sidopanelruta, modal, GitHub Issue-länk och tillhörande JavaScript eftersom besökare annars behöver GitHub-konto.
  - Tog bort den oanvända GitHub-labeln `felsanmälan`.
  - Planerat nytt upplägg: skapa en separat mailadress för felanmälningar och därefter lägga in en enklare kontaktväg på sidan.

- 2026-07-17: Lade till felsanmälan på sidan utan synlig mailadress.
  - Uppdaterade [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) med en ny sidopanelruta `Felsanmälan` och ett modalformulär för saknade turer, fel fartygsnamn, fel tider, dubbletter, fel källa och övriga fel.
  - Formuläret bygger en förifylld GitHub Issue-länk till `ByWilsen-J/farjor-sverige` med aktuell vy, datum, rederifilter, antal visade rader, datauppdatering och användarens beskrivning.
  - Skapade GitHub-labeln `felsanmälan` så inkommande rapporter kan sorteras direkt.
  - Ingen mailadress visas eller används i HTML/JS; som fallback kan rapporttexten kopieras.

- 2026-07-17: Lade till saknad `Mazovia` på Polferries/POLSCA `Świnoujście ↔ Trelleborg`.
  - Utökade [polferries_scraper.py](/Users/jane/Documents/Claude/Projects/Weblänksida/polferries_scraper.py) så den även hämtar Polferries officiella datumtabell `code=st` för `Świnoujście ↔ Trelleborg`.
  - Bytte primärkälla i [route_registry.py](/Users/jane/Documents/Claude/Projects/Weblänksida/route_registry.py) från den gamla POL-AGENT-fallbacken till Polferries datumtabell för Trelleborg-linjen.
  - Resultat i [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json): `Mazovia` finns nu med `67` avgångar `Świnoujście -> Trelleborg` och `39` avgångar `Trelleborg -> Świnoujście`, utan dubbletter.
  - Verifiering: [check_route_coverage.py](/Users/jane/Documents/Claude/Projects/Weblänksida/check_route_coverage.py) passerar med `67/67` aktiva rutter, Polferries/POLSCA har `0` exakta/nära dubbletter och `0` ogiltiga fartygsnamn.

- 2026-07-16: Rättade regressionsfel efter Polferries Gdańsk-Karlshamn-ändringen.
  - Orsak: lokal körning av [update_fartyg.py](/Users/jane/Documents/Claude/Projects/Weblänksida/update_fartyg.py) skedde när TT-Line livekällan gav timeout/403, vilket gjorde att publicerad [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) föll tillbaka till TT-veckoscheman utan fartygsnamn.
  - Åtgärd: återställde TT-Lines senaste fungerande dynamiska fartygsrader från föregående auto-data och lade in verifierade TT-ruttrotationer i både frontend och veckofallback så reservscheman inte blir namnblanka.
  - Lade till [polferries_scraper.py](/Users/jane/Documents/Claude/Projects/Weblänksida/polferries_scraper.py) som hämtar Polferries officiella datumtabell för `Ystad ↔ Świnoujście`; den rutten använder nu `date_table` som primärkälla i [route_registry.py](/Users/jane/Documents/Claude/Projects/Weblänksida/route_registry.py).
  - Resultat: `Ystad ↔ Świnoujście` ersätts av `719` exakta datumrader med fartygsnamn från Polferries-tabellen, och den gamla felaktiga `22:55`-dubbletten på `Świnoujście -> Ystad` finns inte längre.
  - Verifiering: [check_route_coverage.py](/Users/jane/Documents/Claude/Projects/Weblänksida/check_route_coverage.py) passerar med `67/67` aktiva rutter, TT-Line har `0` namnblanka rutter i tabellunderlaget, och Polferries/POLSCA har `0` exakta/nära dubbletter i kontrollen.

- 2026-07-16: Lade till ny Polferries/POLSCA-linje `Gdańsk ↔ Karlshamn`.
  - Verifierade linjen mot Polferries officiella tidtabell `code=gh` och använde den publicerade datumtabellen som kanonisk källa för avgångsdatum, tider och fartyg.
  - Unity Line/POLSCA-sidan användes som stöd för giltighetsperioden `2026-07-06` till `2026-08-16`.
  - Lade in `69` exakta datumrader i [verified_schema_overrides.py](/Users/jane/Documents/Claude/Projects/Weblänksida/verified_schema_overrides.py): `35` avgångar `Gdańsk -> Karlshamn` och `34` avgångar `Karlshamn -> Gdańsk`, med fartygen `Copernicus` och `Skania`.
  - Uppdaterade [route_registry.py](/Users/jane/Documents/Claude/Projects/Weblänksida/route_registry.py), [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html), [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) och [docs/farjelinjer-kallor.md](/Users/jane/Documents/Claude/Projects/Weblänksida/docs/farjelinjer-kallor.md).
  - Hårdnade primär-/reservkällereglerna så verifierad fallback behålls när en utsedd livekälla saknas helt i en körning; annars kan en tillfällig API-timeout radera aktiva rutter.
  - Lokal körning 2026-07-16: TT-Line livekälla timeoutade vid tokenhämtning, men verifierade TT-reservscheman låg kvar och [check_route_coverage.py](/Users/jane/Documents/Claude/Projects/Weblänksida/check_route_coverage.py) passerade med varningar i stället för att sakna rutter.
  - Verifierat med `generera_json.py`, `update_fartyg.py 2026-07-16`, `check_route_coverage.py`, Python `py_compile`, JavaScript `node --check` och regenererad källrapport.

- 2026-05-31: Lade till ny Excel-preset för checklista.
  - Uppdaterade [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) med en separat knapp `Exportera checklista` bredvid den detaljerade Excel-exporten.
  - Checklistan exporterar nuvarande visade lista med datum, riktning, rederi, avgångs-/ankomsttid, hamnförkortningar, fartyg, överfart, avbockningsruta och anteckningskolumn.
  - Den befintliga detaljerade exporten är kvar och bytt etikett till `Exportera detaljerad Excel`.
  - Verifierat med JS-syntaxkontroll och lokal DOM-kontroll av exportknapparna.

- 2026-05-31: Lade till standardfilter för kortlinjer i tabellvyn.
  - Uppdaterade [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) så rederidropdownen startar på `Visa alla utom: Bornholmslinjen, Öresundslinjen, Sundbusserne`.
  - `Alla rederier` betyder nu uttryckligen att dessa tre kortlinjer inkluderas igen.
  - Exportens filtertext och filnamn speglar det valda rederifiltret.
  - Lokal verifiering visade att standardvyn för dagens `Mot Sverige` har `0` synliga rader från kortlinjerna och att `Alla rederier` visar dem igen.

- 2026-05-31: Slutförde aktiv-rutt- och fartygsrevision med en primärkälla per rutt.
  - Lade till [route_registry.py](/Users/jane/Documents/Claude/Projects/Weblänksida/route_registry.py) som central registry för aktiva rutter, nedlagda rutter och dubblettregler.
  - Lade till [check_route_coverage.py](/Users/jane/Documents/Claude/Projects/Weblänksida/check_route_coverage.py) som kvalitetsgrind mot saknade aktiva rutter, nedlagda rutter, dubbla källor, dubbla avgångar och ogiltiga fartygsnamn.
  - Lade till [generate_route_source_report.py](/Users/jane/Documents/Claude/Projects/Weblänksida/generate_route_source_report.py) och genererade [docs/farjelinjer-kallor.md](/Users/jane/Documents/Claude/Projects/Weblänksida/docs/farjelinjer-kallor.md) med rutt, fartygsnamn, antal avgångar och exakt käll-URL per publicerad rutt.
  - Lade till [molslinjen_scraper.py](/Users/jane/Documents/Claude/Projects/Weblänksida/molslinjen_scraper.py) för Molslinjens officiella JSON-LD-katalog:
    - `Bornholmslinjen Ystad ↔ Rønne` med `Express 1` och `Express 5`.
    - `Øresundslinjen Helsingør ↔ Helsingborg` med `Tycho Brahe`, `Aurora` och `Hamlet`.
  - Lade in `Sundbusserne Helsingborg ↔ Helsingør` från officiell sejlplan gällande från `2026-03-20`, med fartygsnamnen `Pernille` och `Jeppe`.
  - Rättade deduperingen så täta liveavgångar inte slås ihop av 60-minutersmatchningen som egentligen bara ska ersätta veckofallbackar.
  - Rättade `Stena Line Grenaa/Grenå ↔ Halmstad` till nedlagd rutt och säkerställde att den varken finns i schema eller avgångsinstanser.
  - Utsedd primärkälla för samtrafik/dubbletter:
    - `DFDS` äger `Klaipėda ↔ Karlshamn` och `Klaipėda ↔ Trelleborg`, även när TT-fartyg förekommer i DFDS API:t.
    - `DFDS` äger `Paldiski ↔ Kapellskär`; Tallink CMS ska inte dubbelpublicera den rutten.
    - `Stena Line Rostock ↔ Trelleborg` filtreras till Stenas egna fartyg (`Skåne`, `Mecklenburg-Vorpommern`) så TT-Line inte dupliceras där.
  - Full omkörning:
    - `generera_json.py`
    - `update_fartyg.py 2026-05-31`
    - `check_route_coverage.py`
    - `py_compile` på uppdaterade Pythonfiler
  - Slutresultat: `14011` avgångsinstanser över publiceringsfönstret `2026-04-30` till `2026-08-31`.

- 2026-05-30: Gjorde full officiell revisionsrunda av ankomster till Sverige per rederi.
  - Verifierade nuvarande inbound-rutter mot officiella källor för `Viking Line`, `Tallink Silja`, `Eckerö Linjen`, `Wasaline`, `DFDS`, `Finnlines`, `Polferries/Polsca/Unity Line`, `Stena Line` och `TT-Line`.
  - Bekräftade och åtgärdade två tydliga systemluckor i publicerad data:
    - `DFDS Brevik -> Göteborg`
    - `DFDS Zeebrugge -> Göteborg`
  - Uppdaterade [dfds_scraper.py](/Users/jane/Documents/Claude/Projects/Weblänksida/dfds_scraper.py) med portkoder/rutter `NOBVK ↔ SEGOT` och `BEZEE ↔ SEGOT`.
  - Uppdaterade [update_fartyg.py](/Users/jane/Documents/Claude/Projects/Weblänksida/update_fartyg.py) så `Tallink` och `DFDS` nu hämtas över hela publiceringsfönstret (`public_start -> public_end`) i stället för bara det dynamiska 14-dagarsfönstret.
  - Effekt av ändringen:
    - `Tallink Silja Tallinn -> Stockholm` och `Åbo -> Stockholm` ligger nu kvar som exakta datumrader långt utanför livefönstret.
    - `DFDS Paldiski -> Kapellskär`, `Klaipėda -> Trelleborg`, `Brevik -> Göteborg` och `Zeebrugge -> Göteborg` ligger nu kvar som exakta datumrader över hela publiceringsfönstret.
  - Synkade [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) och verifierade efter skrivning bland annat:
    - `DFDS Brevik -> Göteborg`: `30` datuminstanser
    - `DFDS Zeebrugge -> Göteborg`: `63` datuminstanser
    - `Tallink Silja Tallinn -> Stockholm`: `92` datuminstanser
    - `Tallink Silja Åbo -> Stockholm`: `100` datuminstanser
  - Lade också till officiellt bekräftade TT-Line Karlshamn-rutter i [ttline_scraper.py](/Users/jane/Documents/Claude/Projects/Weblänksida/ttline_scraper.py):
    - `Klaipėda ↔ Karlshamn`
    - `Travemünde ↔ Karlshamn`
    - `Rostock ↔ Karlshamn`
  - Kvarvarande blockerare efter revisionen:
    - Detta är historiskt överspelat 2026-05-31: TT-Line Karlshamn-rutterna materialiseras nu i lokal `farjor_data.json`.
    - Detta är historiskt rättat 2026-05-31: `Stena Line Grenaa/Grenå ↔ Halmstad` är nedlagd och ska inte publiceras.
    - `Viking Line Långnäs -> Stockholm` samt `Tallink Mariehamn/Långnäs -> Stockholm` är verifierade som stop-/hamnben i officiella källor, men kräver separat modellbeslut eftersom de annars dubblerar huvudrutterna i nuvarande presentationsmodell.

- 2026-05-30: Lade tillbaka saknad Stena Line-rutt `Nynäshamn ↔ Ventspils`.
  - Bekräftade mot Stena Line Freights officiella route code `NYVE` att rutten är aktiv i båda riktningar via deras WordPress-AJAX/livekälla.
  - Uppdaterade [stena_line_scraper.py](/Users/jane/Documents/Claude/Projects/Weblänksida/stena_line_scraper.py) så `NYVE` nu hämtas tillsammans med övriga Stena-rutter, med normalisering för `Stena Baltica` och `Stena Scandica`.
  - Rättade samtidigt Stena-scraperns ankomstdatumlogik så nattavgångar nu får nästa dag som `ankomstdatum` när ankomsttiden är tidigare än avgångstiden.
  - Utökade [verified_schema_overrides.py](/Users/jane/Documents/Claude/Projects/Weblänksida/verified_schema_overrides.py) med verifierat fallbackschema för:
    - `Nynäshamn -> Ventspils`: dagligen `21:15 -> 07:45+1`
    - `Ventspils -> Nynäshamn`: `Mån-Ons 23:00 -> 07:30+1`, `Tor-Lör 22:45 -> 07:45+1`, `Sön 22:30 -> 07:30+1`
  - Lade till UI-fallback i [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) som visar `Stena Baltica / Stena Scandica` för rutten när exakt livefartyg saknas, samt hamnkoden `VNT` för `Ventspils`.
  - Synkade [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) så rutten nu finns i publicerad data med `14` schema-rader och `246` datuminstanser i nuvarande publiceringsfönster `2026-04-30` till `2026-08-30`.

- 2026-05-30: Lade tillbaka saknad Tallink-rutt `Tallinn ↔ Stockholm` i kod och fallback.
  - Aktiverade `("tal","sto")` och `("sto","tal")` i [tallink_scraper.py](/Users/jane/Documents/Claude/Projects/Weblänksida/tallink_scraper.py), där rutten redan var förberedd i port-/rederimappningen men inte låg med i den faktiska hämtlistan.
  - Lade till explicita fartygsmappningar `QUEEN` och `BALTIC_QUEEN` → `Baltic Queen` i samma scraper för att undvika generiska fartygsnamn från Tallink API:t.
  - Lade till UI-fallback för `Tallink Silja|Stockholm|Tallinn` och `Tallink Silja|Tallinn|Stockholm` i [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html), så rutten visar `Baltic Queen` även om livefartyget inte matchar exakt på radnivå.
  - Verifierade mot Tallinks officiella CMS-API den 2026-05-30 att rutten finns aktiv i båda riktningar med `shipCode: "QUEEN"`:
    - `Tallinn -> Stockholm`: `2026-05-30 18:00` ankomst `2026-05-31 10:30`
    - `Stockholm -> Tallinn`: `2026-05-31 17:30` ankomst `2026-06-01 11:00`
  - Skrev därefter in Tallink-datan direkt i [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) via projektets befintliga merge-logik, utan att invänta hela multirederi-kedjan.
  - Verifierade efter skrivning att `farjor_data.json` nu innehåller `27` dynamiska `Tallink Silja`-instanser för `Tallinn ↔ Stockholm` i datumfönstret från `2026-05-30`, varav `13` rader redan bär exakt fartyg `Baltic Queen`.

- 2026-05-26: Slutverifierade TT-Line-fixen i GitHub Actions.
  - Pushade commit `87b5e00` (`Add last-resort TT-Line TLS fallback`) ovanpå senaste auto-commiten och triggade `update-timetables.yml` manuellt igen.
  - Bekräftade att körning `26434933146` gick grönt på `2026-05-26` och att TT-Line i den körningen först föll på verifierad TLS, sedan slog över till den nya smala fallbacken utan certifikatverifiering och därefter hämtade `237` TT-Line-avgångar.
  - Verifierade att workflowen skrev tillbaka uppdaterad [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) i auto-commit `ab0d639` (`Auto: dynamiska avgångar uppdaterade 2026-05-26 (hourly) [skip ci]`).
  - Stickprov mot aktuell JSON visar nu `335` TT-Line-rader av typen `dynamic_schedule` i datumfönstret `2026-05-20` till `2026-06-09`; kvarvarande tomma kärnfält i dessa rader gäller bara exakt `fartyg` (`98` rader) där TT-Lines svar saknade fartygsvärde, inte avgångs- eller ankomsttid.
- 2026-05-26: Felsökte och åtgärdade TT-Line-källan.
  - Reproducerade att TT-Line-sidan och `sailing/info` fungerar via direkt HTTP/curl, vilket visade att problemet inte var ett borttaget endpoint utan den sköra klientkedjan i `ttline_scraper.py`.
  - Verifierade att `https://www.ttline.com/en/timetables/` fortfarande exponerar både dold `__RequestVerificationToken` och samma POST-flöde mot `https://www.ttline.com/sailing/info/`.
  - Uppdaterade [ttline_scraper.py](/Users/jane/Documents/Claude/Projects/Weblänksida/ttline_scraper.py) så den:
    - sätter explicit CA-bundle via `certifi` när den använder `requests`
    - faller tillbaka till `curl` för både tokenhämtning och POST-anrop om Python/TLS-kedjan fallerar
    - gör en sista TT-Line-specifik retry utan certifikatverifiering endast när både verifierad `requests`- och verifierad `curl`-transport har fallerat i samma miljö
    - väljer senaste datum/tid i celler med flera tider, så TT-Lines försenade `Old/New`-rader nu tolkar den nya tiden i stället för den gamla
  - Lokal verifiering visade att TT-Line-scrapern efter fixen hämtar 35 live-rader över två dagar och fyller korrekta ankomsttider/fartyg för rutter som `Travemünde ↔ Trelleborg` och `Trelleborg ↔ Travemünde`.
- 2026-05-25: Slutverifierade tomfältsfixen i publicerad data.
  - Pushade commit `4cf3774` (`Backfill missing timetable arrival fields`) till `main` och triggade `update-timetables.yml` manuellt igen.
  - Bekräftade att körning `26394332342` gick grönt i GitHub Actions.
  - Verifierade direkt mot workflowens nya auto-commit `d0fa61a` att uppdaterad [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) nu har `0` rader med tomma kärnfält i `avgangsinstanser`.
  - Slutsats: både frontend-renderingen och den publicerade backend-datan täcker nu tidigare tomma `anktid`-fält.
- 2026-05-25: Åtgärdade tomma tabellfält från ofullständiga dynamiska rader.
  - Identifierade 59 rader i `avgangsinstanser` med tomma kärnfält, nästan alltid tom `anktid`, främst från `TT-Line`, `DFDS`, `Tallink Silja` och `Stena Line`.
  - Verifierade att problemet låg i ofullständiga `dynamic_schedule`-rader, inte i själva veckoschemat eller tabellrenderingen.
  - Uppdaterade [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) så normaliserade avgångsinstanser nu backfyller saknad `anktid` från:
    - samma rutt + avgångstid på andra datum
    - annars beräknat ruttintervall från verifierade kompletta rader för samma rutt
  - Uppdaterade [update_fartyg.py](/Users/jane/Documents/Claude/Projects/Weblänksida/update_fartyg.py) med motsvarande backend-backfill, så framtida GitHub Actions-körningar inte återintroducerar tomma tabellfält i `farjor_data.json`.
  - Simulerad kontroll på nuvarande data visade att alla 59 tidigare tomma ankomstfält får täckning med den nya logiken.
- 2026-05-25: Verifierade CI-fixen end-to-end i GitHub Actions.
  - Pushade commit `38b6c56` (`Fix legacy dynamic sailing normalization`) till `main` och triggade `update-timetables.yml` manuellt.
  - Bekräftade att nya körningen `26393939678` gick igenom grönt på `2026-05-25` och att den tidigare `.items()`-kraschen i `legacy_dynamic_sailings(...)` därmed är löst.
  - Workflowen hann också skriva tillbaka uppdaterad [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) i automatisk commit `71ae7d1` (`Auto: dynamiska avgångar uppdaterade 2026-05-25 (hourly) [skip ci]`).
  - Kvarvarande observationer i grön körning: Viking Line gav fortfarande `403 Forbidden` på sin server-side-källa och TT-Line gav fortfarande SSL/CSRF-problem, men dessa loggas nu som fel utan att workflowen kraschar eller stoppar hela uppdateringen.
- 2026-05-25: Felsökte och patchade GitHub Actions-felet i `update-timetables.yml`.
  - Hämtade faktisk logg för körning `26392655565` via `gh run view --log`.
  - Bekräftade att felet inte låg i checkout eller Python-setup utan i `python3 update_fartyg.py "2026-05-25"`.
  - Identifierade konkret traceback i [update_fartyg.py](/Users/jane/Documents/Claude/Projects/Weblänksida/update_fartyg.py): `legacy_dynamic_sailings(avgangar_datum)` kraschade med `AttributeError: 'list' object has no attribute 'items'`.
  - Verifierade att nuvarande [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) innehåller `fartyg_datum` och `avgangar_datum` som `datum -> list` i stället för det äldre `datum -> dict`-formatet som skriptet förväntade sig.
  - Patchade [update_fartyg.py](/Users/jane/Documents/Claude/Projects/Weblänksida/update_fartyg.py) med defensiv normalisering av båda legacy-fälten innan de läses, så workflowen accepterar både gammalt och nuvarande JSON-format.
  - Lokal fullkörning kunde inte verifieras 1:1 eftersom den här maskinen bara har `python3` = `3.9.6`, medan workflowen kör Python `3.11` och skriptet använder `datetime.UTC`. Själva root-cause-fixen är dock statiskt verifierad mot den failande kodvägen.
- 2026-05-25: Felsökte GitHub-åtkomst i Codex-miljön.
  - Verifierade att lokal `gh`-CLI inte är inloggad i denna miljö (`gh auth status` returnerar att ingen GitHub-host är inloggad).
  - Verifierade att Codex GitHub-connectorn fortfarande har partiell åtkomst till kontot; den kunde lista nyliga PR/issues från andra repos under `ByWilsen-J`.
  - Verifierade att repots `origin` pekar på `git@github.com:ByWilsen-J/farjor-sverige.git`.
  - Bekräftade att `git ls-remote origin` först fallerade i sandbox med DNS-felet `Could not resolve hostname github.com`, men fungerade utanför sandbox och kunde läsa `HEAD`/`main`.
  - Bekräftade att SSH-nyckeln `~/.ssh/farjor_cowork` redan är korrekt kopplad till GitHub-kontot; `ssh -T` svarar `Hi ByWilsen-J!`.
  - Genomförde `gh auth login` via device flow och verifierade därefter att `gh repo view`, `gh run list` och `gh api user` fungerar mot GitHub.
  - Noterade samtidigt att `gh auth status` fortfarande rapporterade ogiltig sparad default-token och att `gh auth token` inte kunde läsa någon lokalt lagrad OAuth-token. Det betyder att åtkomsten fungerar i praktiken för testade kommandon, men att lokal credential storage i denna Codex-miljö inte blev konsekvent.
  - Försök att göra en permanent lokal fix via `gh auth login --insecure-storage` stoppades av Codex säkerhetspolicy eftersom klartextlagring av token kräver uttryckligt användargodkännande.
  - Slutsats: problemet är inte repoaccess eller SSH, utan kombinationen av sandboxad nätverksblockering och instabil/låst lokal tokenlagring för `gh` i denna Codex-session. Säkrast fallback är SSH för git och antingen GitHub-connectorn eller en manuellt godkänd `gh`-lagringsmetod.
- 2026-05-25: Påbörjade CI-felsökning för `update-timetables.yml`.
  - Verifierade att den röda markeringen ligger i workflowsteget `Hämta dynamiska datumrader`, alltså själva körningen av `python3 update_fartyg.py`, inte i checkout/setup-stegen.
  - Bekräftade att Node 20-meddelandet i GitHub Actions bara är en varning om framtida depreciering för `actions/checkout@v4` och `actions/setup-python@v5`, inte den direkta orsaken till exit code `1`.
  - Noterade att senaste automatiska commit från timworkflowen i git-historiken är `2026-05-20`, vilket tyder på att felet sannolikt började efter ombyggnaden av `update_fartyg.py` och workflowen `2026-05-21`.
  - GitHub-pluginens token var utgången i denna miljö, så faktisk Actions-logg kunde inte hämtas direkt härifrån. Nästa steg är att läsa tracebacken i den failande steploggen eller hårdna skriptet kring runtime-/JSON-fel.
- 2026-05-22: Tog bort Wagenborg helt och justerade fartygsvisning för Eckerö/DFDS.
  - Uppdaterade [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) så `Wagenborg` inte längre publiceras i `meta.rederier`, `schema` eller `avgangsinstanser`.
  - Uppdaterade [generera_json.py](/Users/jane/Documents/Claude/Projects/Weblänksida/generera_json.py) så `Wagenborg` filtreras bort redan vid framtida JSON-generering från Excel-källan.
  - Justerade [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) så `M/S Eckerö` inte feltolkas som en fartygsrotation och därför inte längre renderas som `M / S Eckerö`.
  - Lade in rutt-specifik komprimering i [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) så DFDS `Klaipėda ↔ Karlshamn` visas som `Luna Seaways / Optima Seaways / RH / NH / ND` när exakt fartyg saknas och fallbackrotation används.
  - Rensade [docs/rederi-kallmatris.md](/Users/jane/Documents/Claude/Projects/Weblänksida/docs/rederi-kallmatris.md) från den nu inaktuella Wagenborg-raden.
- 2026-05-21: Lade till minimal noindex-konfiguration för GitHub Pages.
  - Skapade [robots.txt](/Users/jane/Documents/Claude/Projects/Weblänksida/robots.txt) i projektroten med `User-agent: *` och `Disallow: /` för att avråda all crawlning/indexering.
  - Lade in `<meta name="robots" content="noindex, nofollow">` i [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) och [farjor.html](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor.html) utan att ändra routing, styling eller GitHub Pages-deployment.
  - Behöll övriga head-taggar, inklusive redirect och canonical på `farjor.html`, eftersom användarbehovet här är minskad upptäckbarhet snarare än åtkomstskydd.
- 2026-05-21: Tog bort `CLdN / Cobelfret` helt ur publicerad data och dokumentation.
  - Uppdaterade [generera_json.py](/Users/jane/Documents/Claude/Projects/Weblänksida/generera_json.py) så `CLdN / Cobelfret` filtreras bort redan vid JSON-generering från Excel-källan, i stället för att bara döljas i frontend.
  - Synkade [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) så rederiet, dess `Göteborg ↔ Killingholme`-veckorader, intervallelement och tillhörande datuminstanser inte längre publiceras.
  - Tog bort den nu överflödiga frontend-exkluderingen i [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) och rensade `docs/rederi-kallmatris.md` från CLdN-raden.
  - Bekräftade att den enda förekomsten av `Logent Ports Ro-Ro terminal` låg i den gamla CLdN-anmärkningen och därmed försvann samtidigt.
- 2026-05-21: Gjorde Stena-prioritering och UI-normalisering efter användar-QA.
  - Uppdaterade [update_fartyg.py](/Users/jane/Documents/Claude/Projects/Weblänksida/update_fartyg.py) med route-day-pruning så `weekly_schedule` tas bort för samma datum/rutt när `dynamic_schedule` finns, vilket gör Stena-rutterna konsekventa i det dynamiska fönstret.
  - Synkade [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) mot den nya prioriteringslogiken och verifierade att Stena Line för aktuell dag nu bara visar live-rader för sina live-rutter.
  - Uppdaterade [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) så källchipsen inte längre visas i listan, men källtypen ligger kvar sist i info-rutans tooltip.
  - Bytte standardvyn vid första laddning från `Ankomster till Sverige` till `Avgångar mot Sverige`.
  - Kortade riktningsbadges i tabellen till `↓ IN`, `↑ UT` och `Avg→SE` utan att röra valknapparna i högerpanelen.
  - Tog bort prefixet `Rotation:` i fartygskolumnen men behöll tooltip-förklaringen om verifierad ruttrotation.
  - Fixade tidsstämpeln i `Om sidan` så `DATA.meta.uppdaterad` visas i svensk lokal tid i stället för rå UTC, och lade till cache-busting/no-store vid hämtning av `farjor_data.json`.
- 2026-05-21: Lade in verifierad TT-Line-fallback i genereringskedjan.
  - Lade till [verified_schema_overrides.py](/Users/jane/Documents/Claude/Projects/Weblänksida/verified_schema_overrides.py) som ersätter ofullständiga Excel-rader för TT-Line med verifierade officiella standardtidtabeller för `Travemünde ↔ Trelleborg`, `Świnoujście ↔ Trelleborg` och `Klaipėda ↔ Trelleborg`.
  - Uppdaterade [generera_json.py](/Users/jane/Documents/Claude/Projects/Weblänksida/generera_json.py) så att override-lagret alltid appliceras innan `farjor_data.json` och `avgangsinstanser` byggs.
  - Synkade nuvarande [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) mot override-lagret och bekräftade att TT-Line-rutterna nu materialiseras som `weekly_schedule` även långt utanför det dynamiska fönstret.
  - Normaliserade [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) så TT-Lines `Klaipėda`-rader inte får avvikande kategori mot övriga TT-Line-rader i fallback-/extraradslogiken.
- 2026-05-21: Gjorde innehålls- och källtextrevision efter datuminstans-ombyggnaden.
  - Verifierade prioriterade rederier/rutter mot officiella källor med fokus på `Polferries (POLSCA)`, `TT-Line`, `Stena Line`, `Tallink Silja`, `DFDS`, `Finnlines` och `Viking Line`.
  - Uppdaterade [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) så fallbackfartyg med flera möjliga fartyg visas som `Rotation: ...` i stället för att se ut som exakt fartyg.
  - Rensade info-tooltipar från generisk revisionsprosa och gamla prefix som `KORRIGERING:` / `STATUSÄNDRING:` / `STRUKTURÄNDRING:`, men bevarade riktiga användarkommentarer.
  - Gjorde datakälltexten i tooltipen råfältsbaserad i stället för badge-baserad, så exakta rader kan visa t.ex. `Live-tidtabell · TT-Line timetable endpoint` även när chippen bara visar `Live`.
  - Förtydligade operatörsraden i tooltipen när UI-visningsnamn skiljer sig från faktisk källa, t.ex. `Polferries (POLSCA)` bakom `Polsca`.
  - Uppdaterade [update_fartyg.py](/Users/jane/Documents/Claude/Projects/Weblänksida/update_fartyg.py) och [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json) så exakta datumrader får komplett källmeta (`kalla`, `source_label`, `source_detail`, `source_type`) och så legacy-fälten speglas från `avgangsinstanser`.
  - Normaliserade flera gamla anmärkningar i [farjor_data.json](/Users/jane/Documents/Claude/Projects/Weblänksida/farjor_data.json), särskilt för `Tallink Silja`, `DFDS (tidigare Tallink Silja)`, `Stena Line`, `Polferries (POLSCA)` och Viking/Birka-rader där äldre text blivit missvisande efter ombyggnaden.
- 2026-05-21: Slutförde första produktionsversionen av den nya datuminstans-modellen.
  - Lade till [schedule_instances.py](/Users/jane/Documents/Claude/Projects/Weblänksida/schedule_instances.py) som materialiserar veckoschema till datuminstanser inom ett fast publiceringsfönster och merge:ar in exakta dags-/liveavgångar.
  - Uppdaterade [generera_json.py](/Users/jane/Documents/Claude/Projects/Weblänksida/generera_json.py) så att `farjor_data.json` alltid innehåller `avgangsinstanser` redan från basgenereringen.
  - Byggde om [update_fartyg.py](/Users/jane/Documents/Claude/Projects/Weblänksida/update_fartyg.py) så att dynamiska källor uppdaterar samma instanslager, bevarar källmeta och inte längre kräver fartygsnamn för att en exakt avgång ska få existera.
  - Rättade fallback-parsern för äldre dynamiska nycklar så att tider som `13:30` inte längre feltolkas som rutttext.
  - Lät scrapers för `DFDS`, `Tallink`, `Finnlines`, `Stena Line`, `TT-Line` och `Viking Line` bära med `kalla`, `source_label`, `source_detail` och i förekommande fall status/kommentar.
  - Uppdaterade [index.html](/Users/jane/Documents/Claude/Projects/Weblänksida/index.html) så att `DATA.avgangsinstanser` är primär kandidatlistekälla och så att live-/datumkällor märks upp i rederikolumn och info-ruta.
  - Delade upp GitHub Actions i timvis uppdatering av dynamiska avgångar och separat daglig backfill via [update-timetables.yml](/Users/jane/Documents/Claude/Projects/Weblänksida/.github/workflows/update-timetables.yml) och [daily-backfill.yml](/Users/jane/Documents/Claude/Projects/Weblänksida/.github/workflows/daily-backfill.yml).
  - Städade projektroten genom att flytta research-rapporter till [docs/research](/Users/jane/Documents/Claude/Projects/Weblänksida/docs/research) och äldre backup-/överlämningsfiler till [archive](/Users/jane/Documents/Claude/Projects/Weblänksida/archive).
- 2026-05-21: Förberedde automation- och dokumentationsspåret för den nya körmodellen.
  - Lade till `docs/automation-kormodell.md` med fyra tydliga körspår: `statisk bas`, `timvis dynamisk uppdatering`, `daglig backfill` och `daglig trafikbevakning`.
  - Länkade `docs/ombyggnadsarkitektur.md` till den nya körmodellen så målarkitektur och driftupplägg hänger ihop.
  - Uppdaterade `.github/workflows/update-timetables.yml` med tydligare namn, `concurrency` och manuella bridge-lägen för `dynamic_refresh` respektive `daily_backfill`, utan att ändra nuvarande schemalagda 14-dagarskörning.
- 2026-05-21: Gjorde en full nulägeskartläggning av tidtabellskedjan inför planerat omtag av logiken.
  - Bekräftade att `farjor_data.json` genereras från Excel-arken `Schemaregister` och `Schemaregister_Intervall` via `generera_json.py`, alltså med veckoschema/intervall som grundkälla.
  - Bekräftade att `update_fartyg.py` bara uppdaterar `fartyg_datum` och `avgangar_datum` för 15 dagar framåt och att GitHub Actions i dag bara kör detta var 14:e dag.
  - Bekräftade att frontend i `index.html` fortfarande bygger kandidatlistan från `DATA.schema` för alla datum och först därefter lägger på `polsca_datum`, `avgangar_datum` och `fartyg_datum` med högre prioritet.
  - Hittade att renderingsnyckeln inkluderar exakt avgångstid, vilket innebär att en live-/datumrad med justerad tid inte säkert ersätter veckoraden utan kan visas parallellt med den.
  - Bekräftade att `DATA.intervall` i praktiken inte används i nuvarande rendering och att trafikinformation/avvikelsemeddelanden ännu inte hämtas in maskinellt.
  - Kartlade källor per rederi: server-side datumimport finns för `Tallink Silja`, `DFDS`, `Finnlines`, `Stena Line` och `TT-Line`; `Viking Line` saknas just nu i `avgangar_datum`; `Polsca` använder separat `polsca_datum`; `Wasaline`, `Eckerö Linjen` och flera mindre rederier är fortsatt statiska.
- 2026-05-20: Lade till generell schemadedupering i `index.html`.
  - Gick igenom dubblettmönster systematiskt i `schema`, `avgangar_datum` och `polsca_datum`.
  - Datumimporterna visade inga motsvarande när-dubbletter; problemet låg i veckoschemat.
  - Lade därför in en kandidatfiltrering som tar bort uppenbara schemadubletter innan rendering:
    exakta kopior med samma rutt/tid samt nästan-identiska schemaavgångar inom 15 minuter med samma rutt och ankomsttid.
  - Det fångar bl.a. POLSCA `Świnoujście → Ystad` `22:45/22:55` och dubbla Viking-rader `Stockholm ↔ Mariehamn` utan att röra datumrader eller live-import.
- 2026-05-20: Filtrerade bort felaktig Viking-specialtid i `index.html`.
  - Hittade att en avvikande Viking Line-rad för `Helsingfors → Stockholm` låg kvar som om den vore normal veckotrafik, vilket skapade en extra inkommande 10:00-rad i majvyn.
  - Lade till datumstyrd filtrering för den avvikande Viking-tiden så den bara visas inom sitt marsintervall i stället för året runt.
  - Resultatet är att den extra tredje 10:00-ankomsten från Helsingfors försvinner, medan Tallinks verifierade 10:00-rad lämnas kvar.
  - Lade också till Viking-fallback i fartygskolumnen så `Viking Cinderella / Gabriella` visas när live-/datumdata saknas, i stället för tomt streck.
- 2026-05-20: Rättade riktningstolkning i `index.html` efter regressionsfel i tabellrader.
  - Flyttade beslut om `passerad`-status och vilken tidskolumn som ska vara visuellt primär från ruttbygget till den faktiska radlabeln (`Inkommande`, `Utgående`, `Mot Sverige`).
  - Det gör att samma resa nu kan visas korrekt i olika vyer utan att återanvända fel status eller fel fetmarkerad tid från en annan riktning.
  - `Inkommande` använder nu alltid ankomsttid som primär/aktuell tid, `Utgående` avgångstid och `Mot Sverige` avgångstid, samtidigt som `Mot Sverige` fortsatt kräver att både avgång och ankomst har passerat för att räknas som inaktuell.
- 2026-05-20: Justerade riktningstider och byggde om användarpanelen i `index.html`.
  - `Inkommande`: avgångstiden tonas nu ned i ljusgrått eftersom svensk ankomst är den relevanta händelsen.
  - `Utgående`: ankomsttiden tonas nu ned i ljusgrått eftersom svensk avgång är den relevanta händelsen.
  - `Mot Sverige`: ankomsttiden tonas ned i ljusgrått i UI, men raden räknas som passerad först när både avgångstid och ankomsttid/-datum har passerat.
  - Tog bort generell nedtoning av hela passerade rader och flyttade i stället passerad-markeringen till den tidskolumn som faktiskt är operativt relevant.
  - Gjorde om högerpanelen till en mer kompakt blocklayout med tydligare sektioner, pillknappar för listtyp och större knappar för `Hela dygnet` respektive `Endast aktuella`.
- 2026-05-20: Förbättrade TT-Line-fartygslogiken i `index.html`.
  - TT-Line använder nu same-day-matchning med tolerans mot `avgangar_datum` på exakt samma rutt när dagsvyn och veckoschemat skiljer sig något i avgångstid.
  - Det gör att aktuellt fartyg från TT-Lines dagsvy kan användas i fler rader i stället för att falla tillbaka till stora rotationslistor.
  - När exakt eller tolerant dagsmatchning ändå saknas visas TT-Lines fallback som kompakta fartygskoder, t.ex. `HF`, `ND`, `PP`, i stället för långa namnlistor.
  - Synkade också TT-Lines `TB`-kod mellan frontend och scraper så att både nuvarande och äldre värden komprimeras till samma kortformat.
- 2026-05-20: Rättade passerad-logik och lade till kommandefilter i `index.html`.
  - Inkommande rader markeras nu som passerade först när svensk ankomsttid har passerat, inte när utländsk avgångstid har passerat.
  - Utgående rader markeras fortsatt utifrån svensk avgångstid, så samma regel används konsekvent i blandad vy och i respektive riktning.
  - Lade till två knappar i sidpanelen: `Visa bara kommande` och `Visa alla`, så färdiga turer kan döljas utan att ändra datum eller rederifilter.
- 2026-05-20: Teknisk QA och datumlogik-fix i `index.html`.
  - Rättade `passerad`-logiken så att tidigare avgångar bedöms mot radens faktiska avgångsdatum, inte bara valt visningsdatum.
  - Rättade ankomstdatum för exakt importerade datumrader så att nattankomster grupperas på verkligt ankomstdygn även när källmetadatan anger samma datum som avgången.
  - Lade till defensiv felhantering i Excel-exporten så sidan inte kraschar om `XLSX`-biblioteket från CDN inte har laddats.
- 2026-05-20: Gjorde om visningslogiken, standardvyn och ruttkomplettering i `index.html`, `farjor.html` och `farjor_data.json`.
  - Tog bort dagfliksknapparna helt och införde i stället en tydlig knappstyrd tillämpning av datum/listval/rederifilter i sidpanelen.
  - Sidan startar nu i `Ankomster till Sverige` för dagens datum.
  - `Alla ankomster / avgångar` ligger nu i en enda tabell och sorteras efter svensk hamnhändelse, dvs ankomsttid till svensk hamn respektive avgångstid från svensk hamn.
  - `Ankomster till Sverige` bygger nu på ankomstdatum till svensk hamn, inklusive turer som avgått föregående dygn.
  - Flyttade kolumnen `Överfart` till efter `Fartyg` och högerställde `Avg.hamn`.
  - List-/sektionstitlar visar nu också valt datum och veckodag direkt i rubriken.
  - Lade till bredare dynamiska ruttfallbacks från `fartyg_datum` så att färjenamnskolumnen fylls även när exakta avgångstider inte matchar veckoschemat.
  - Lät datumrader från `fartyg_datum` komplettera saknade/underrapporterade TT-Line- och DFDS-rutter till/från Sverige i UI:t.
  - Lade in Finnlines `Malmö ↔ Świnoujście` i `farjor_data.json` med officiella tider från Finnlines ruttsida.
  - Verifierade att Unity Line-/POLSCA-trafiken `Świnoujście ↔ Trelleborg` kommer med i kandidatunderlaget via datumdatan och nu syns i logiken för ankomster/avgångar.
- 2026-05-20: Tog bort gråmarkeringen av passerade turer i `index.html` och `farjor.html`.
  - Passerade turer markeras inte längre visuellt, eftersom markeringen blev missvisande när man bytte lista eller datum.
- 2026-05-20: Lade in Stena Line `Göteborg ↔ Frederikshavn` i datalagret.
  - Hämtade officiella veckotider från Stena Line Freight route `GOFR` och skrev in rutten i `farjor_data.json`.
  - Lade till `Frederikshavn` i hamnlistan och `FRH` som UI-kod.
  - Lade till Stena-fallback för `Göteborg ↔ Frederikshavn` som `Stena Danica / Stena Jutlandica`.
  - Uppdaterade `stena_line_scraper.py` så `GOFR` följer med i framtida fartygsuppslag och normaliserar `Stena Danica` / `Stena Jutlandica`.
- 2026-05-20: Gjorde om UI-strukturen i `index.html` och `farjor.html`.
  - Flyttade dagflikar, datumväljare, visningslägen, Excel-export och nytt rederifilter till högerpanelen.
  - Toppfältet visar nu bara aktuell listas datum och veckodag.
  - Lade till rederiöversikt i sidpanelen som grupperar normaliserade rederier med deduplicerade fartyg och ruttpar.
  - Lade till färgkodning per rederi i tabellen för snabbare scanning.
  - Förkortade hamnrubriker till `Avg.hamn` / `Ank.hamn`, lade in smal separator-kolumn och uppdaterade hamnkoder:
    `GRI`, `TKU`, `KAR`, `VAS`, `GHE`, `KAA`.
  - Tog bort texten `Tidpunkt passerad`; passerade avgångar markeras nu endast visuellt med grå rad/text.
  - Tog bort `ca` från visade avgångs- och ankomsttider samt från exporterad tidsvisning.
  - Lade till rederifilter som samverkar med vyerna `alla`, `mot Sverige`, `ankomster till Sverige` och `från Sverige`, samt påverkar radantal och Excel-filnamn/export.
  - Normaliserar nu `Polferries (POLSCA)`, `Polferries`, `POLSCA` och `Unity Line` till ett UI-namn: `Polsca`.
  - Lade till `routeFleetFallback(...)` för ruttrotationer när `getFar(...)` inte hittar exakt fartyg, bl.a. för Stena, Viking, Finnlines och Polsca.
- 2026-05-20: Gick igenom ruttäckning mot officiella källor.
  - POLSCA officiellt: `Świnoujście–Ystad`, `Świnoujście–Trelleborg` och `Gdańsk–Nynäshamn` är aktiva; `Gdańsk–Karlshamn` anges som under operativ förberedelse med planerad start slutet av Q2 2026.
  - Unity Line officiellt: trafikerar `Świnoujście–Ystad` och `Świnoujście–Trelleborg`; nuvarande JSON saknar separat Unity-källa men UI:t visar dessa under `Polsca` där de finns i data/fallback.
  - Stena officiellt: `Göteborg–Frederikshavn` finns som route på Stena Line Freight, men saknas fortfarande i `farjor_data.json`.
  - TT-Line officiellt: ruttnätet omfattar fler Sverigekopplade rutter än nuvarande schema visar, bl.a. båda riktningar för `Travemünde–Trelleborg` och `Świnoujście–Trelleborg`, samt `Klaipėda–Karlshamn`; dessa saknas helt eller delvis i nuvarande JSON.
- 2026-05-20: Förbättrade tabell-UI och tidsnormalisering i `index.html` och `farjor.html`.
  - Lade till kolumn för total överfartstid och normaliserar ankomsttider till riktiga klockslag även när källdatan bara anger varaktighet, t.ex. DFDS `+27h`.
  - Tar bort `+1`, `(SE)`, `(FI)` och `nästa dag` från själva tidraden och visar i stället veckodag under tiden.
  - Konverterar visade tider till svensk tid i frontenden för både avgång och ankomst.
  - Markerar passerade avgångar med grå rad + texten `Tidpunkt passerad`.
  - Förkortar hamnar till koder i tabellen, t.ex. `TRE`, `TRA`, `GOT`.
  - Gör aktiv sorteringskolumn fet och övriga kolumnrubriker normala.
  - Rättade POLSCA/Unity-relaterade fartygskoder så `GAL` visas som `Galileusz` och `EPS` som `Epsilon`.
  - Lade till separat Unity Line-länk i sidomenyn och uppdaterade texten i `Om sidan`.
  - Fixade trasig HTML-länk i MarineTraffic-raden för Trelleborg/Ystad.
- 2026-05-20: Fixade fartygslogiken i `index.html` och `farjor.html`.
  - Slutade tolka verifieringstexter som `Verifierat mot finnlines` och `Verifierat via rostocktrelleborg` som fartygsnamn.
  - Plockar ut kända faktiska fartygsnamn ur anmärkningar, t.ex. `Viking Glory`, `Viking Cinderella` och Stenas Gdynia-Karlskrona-rotation.
  - Fixade datumbyte så live-uppslag hämtas om när användaren byter datum via datumfält.
  - Fixade ankomstdagens veckodag och dubbel `+1` i ankomsttider.
  - Lade till DFDS Göteborg-rutter i live-/backend-uppslag.
- 2026-05-20: Uppdaterade `dfds_scraper.py` med DFDS-rutterna Immingham-Göteborg och Ghent-Göteborg.
- 2026-05-20: Lade till `finnlines_scraper.py`, `stena_line_scraper.py` och `ttline_scraper.py`.
  - Kopplade in alla tre i `update_fartyg.py`.
  - Anpassade Finnlines till aktuellt GraphQL-schema (`SailingsQuery` + union-fragment).
  - Parser för Stena Line Freight läser WordPress-AJAX och normaliserar fartygsnamn.
  - Parser för TT-Line hanterar CSRF-token, cookies, HTML-tabell och `abbr title` för fullständiga fartygsnamn.
  - Körning 2026-05-20 fyllde `farjor_data.json` med 713 fartygsuppslag över 15 datum.
  - Fixade lokal datumformatering i frontend (`dStr`) så `fartyg_datum` inte slår en dag fel vid datumväljare.

## Beslut och motiveringar

- Alla aktiva Sverige-rutter ska finnas i `route_registry.py` med exakt en primärkälla. Motiveringen är att källvalet ska vara granskbart och testbart, inte bero på vilken scraper som råkar leverera först.
- Nedlagda rutter och dubblettkällor ska listas explicit i samma registry. Motiveringen är att en borttagen rutt annars lätt kommer tillbaka via gammalt veckoschema eller legacy-data.
- Kortlinjer med hög turtäthet får bara publiceras i huvudtabellen när det finns verifierbar tidtabell/import. `Sundbusserne` har officiell sejlplan med fartygsnamn och publiceras. `Color Line Strömstad ↔ Sandefjord` publiceras sedan 2026-12-08 från rederiets datum-API; saknas data visas linjen som "Inte med i listan" (användarbeslut 2026-12-08: både översikt och lista).
- Webbplatsen ska förbli publikt åtkomlig via direkt-URL men aktivt avråda sökmotorindexering via `robots.txt` och `meta name="robots"`. Motiveringen är att minska oavsiktlig upptäckbarhet utan att införa autentisering eller påverka GitHub Pages-driften.
- `CLdN / Cobelfret` ska inte längre publiceras alls i webbplatsens data eller dokumenterade källmatris. Motiveringen är att användarbehovet nu är att helt ta bort rederiet och dess terminalreferenser, inte bara dölja det i UI:t.
- `Wagenborg` ska inte längre publiceras alls i webbplatsens data, UI-fallbacks eller dokumenterade källmatris. Motiveringen är att användarbehovet nu är att rederiet inte ska förekomma över huvud taget i listor eller källöversikter.
- Nästa större omtag bör bygga på avgångsinstanser per datum, inte på att veckoschemat alltid renderas först. Motiveringen är att exakt dagsdata då kan vara systemets sanning i stället för ett overlay-lager.
- Live-/datumkällor ska prioriteras per rutt och rederi i en uttrycklig källhierarki. Motiveringen är att undvika dagens blandning där vissa rader kommer från veckoschema, andra från exakta datum och andra från browsercache utan gemensam regelmotor.
- Browser-side livehämtning ska inte vara primär uppdateringsmekanism för produktionsdata. Motiveringen är att GitHub-sidan annars saknar gemensam, automatiskt uppdaterad källa och olika besökare kan se olika resultat.
- Trafikinformation ska behandlas som egen datakälla separat från tidtabell. Motiveringen är att avvikelser, inställda avgångar och kommentarer per avgång inte passar som fri text i dagens statiska anmärkningar.
- Visuell nedtoning ska ske på den irrelevanta tidskolumnen, inte på hela raden. Det gör att operatören fortfarande direkt ser den tidpunkt som är viktig för respektive listtyp.
- `Mot Sverige` ska fortsätta ses som aktuell tills både avgång och ankomst har passerat. Motiveringen är att färjan fortfarande är operativt relevant efter avgång så länge den ännu inte nått Sverige.
- `Alla ankomster / avgångar` ska vara en enda kronologisk tabell, inte delas upp efter färjetyp. Användarbehovet är att se svenska hamnhändelser i tidsordning oavsett om turen är pax, RoRo eller frakt.
- ~~Datum, listval och rederifilter ska inte auto-uppdatera vid varje klick/ändring.~~ Ersatt 2026-12-08 av användarbeslut: filter och period uppdaterar listan direkt.
- Användarbeslut 2026-12-08: Mot Sverige är standardval. Riktningar väljs som kryssrutor (minst en), period som datumintervall, filter i sidopanelen, ortnamn normaliseras och exporten är en allmän "Exportera vald lista till Excel" som skriver ut aktuellt urval.
- För `Ankomster till Sverige` måste urvalet baseras på ankomstdatum i svensk hamn, inte bara avgångsdatum från utrikeshamn. Därför tittar frontend nu bakåt flera dygn i källdatat.
- När officiella eller semiofficiella datumrader redan finns i `fartyg_datum` används de som komplement för att få in rutter som saknas eller är underrepresenterade i veckoschemat.
- Fartygsnamn ska bara visas när datan faktiskt ser ut som fartygsdata. Verifierings-/källtext ska ligga kvar i info-tooltip, inte i fartygskolumnen.
- För rader där bara en rotationslista finns i källdatan visas rotationslistan, eftersom exakt avgångsfartyg saknas i nuvarande JSON.
- `Polferries`, `POLSCA` och `Unity Line` visas gemensamt som `Polsca` i UI för att matcha nuvarande användarbehov och den sammanslagna POLSCA-brandingen från 2026-03-30.
- Unity Line bryts inte ut som separat tabellrederi förrän vi har en faktisk egen importkedja eller datumkälla. Att bara länka till Unity Line räcker inte för tabellbehovet.
- Ruttluckor som bekräftas på officiella rederisidor dokumenteras i loggen först och läggs in i JSON först när vi har verifierbar tidtabell/importväg, för att undvika att gissa avgångstider.
- Exakta fartygsnamn för fler rederier bör lösas via schemalagda API-skrapare, inte genom att hårdkoda gissningar i frontenden.
- Tidssträngar normaliseras i frontenden i stället för att skriva om hela `farjor_data.json`, eftersom källdatan blandar klockslag, tidszonstexter och rena varaktigheter.
- POLSCA/Unity Line hanteras tills vidare som nuvarande datakälla tillåter: UI:t visar ett enhetligt rederinamn `Polsca`, men Unity Lines avgångar ligger fortfarande inte som egen källa i JSON.

## Pågående arbete

Inget pågående implementationsarbete. Publicering 9af2444 verifierad: Pages-körning 39673473786 och den nya dagliga felsökningens provkörning 39673510467 passerade. Publicerad JSON matchade 18 661 verifierade avgångar. Senaste verkliga driftskontroll finns i docs/site-health-checks.json.

## Problem / blockerare

- Finnlines GraphQL och TT-Line livekälla gav 403 vid senaste hämtning; verifierade reservscheman används. Viking Line har fortsatt maskinell åtkomstbegränsning och använder veckoschema.
- Molslinjens officiella katalog täcker endast kommande avgångar, inte hela fyramånadersperioden. Tidigare datumdata och dokumenterad fallback bevaras där uppgifter saknas; inga nya tider gissas.
- Wallenius-SOL:s äldre intervallkälla omdirigerar till en sida under uppbyggnad. Den oanvända intervallpostens proveniens behålls och länken är markerad för manuell granskning.
- Tre äldre laevagraafik.ee-källhänvisningar ger nätfel. Proveniens bevaras tills underlagets tider har verifierats mot ersättningskälla; aktuella exakta DFDS/Tallink-rader har officiella källor.
- Color Line importeras från rederiets datum-API (2026-12-08). API:t är odokumenterat och kan ändras; vid fel ligger senast hämtade dagar kvar och linjen visas annars som "Inte med i listan". Separata trafikmeddelanden/inställda turer för övriga rederier kräver vidare arbete.
- TT-Lines Karlshamn-reserv gäller endast 2026; ny årsutgåva behövs före 2027. Perioder för Eckerö/Wasaline respekteras. HTTP 200 bevisar inte att innehållet är aktuellt eller komplett.

## Nästa steg

1. Prioriterat: återverifiera Viking Lines API och återställa liveimport för TT-Line/Finnlines genom fortsatt utredning av officiella källor/anropsvägar. Dokumentera faktiska försök och resultat; reservscheman är driftstöd under tiden.

- Följ rapportartefakter och misslyckade GitHub-jobb. Kvarvarande osäkra källändringar kräver verifiering; ingen automatisk gissning av tider/domäner.
- Återvalidera blockerade källor och ersätt äldre tredjepartsunderlag först efter innehållsjämförelse.
- Granska nya års-/säsongstidtabeller innan reservscheman löper ut; utöka med officiella trafikmeddelanden. Color Lines `api/sailings/deviations/active` kan användas för trafikmeddelanden.

## TODO / backlog

- [x] 2026-10-21: Rätta bekräftade tidtabellsbortfall och skapa automatiska kvalitetsgrindar.
- [x] 2026-10-21: Löpande källrapport och daglig schemalagd länk-/driftkontroll med säker automatisk återhämtning.

- [x] Besluta och dokumentera ny källhierarki per rederi/rutt: `live datumkälla` -> `statisk datumtabell` -> `veckoschema` -> `ingen visning`.
- [x] Bygg om datamodellen så att avgångar lagras som datuminstanser och inte primärt som veckomönster.
- [ ] Inför separat datalager för trafikinformation/avvikelser per rederi och avgång.
- [x] Begränsa synliga/importerade datum till 3 månader framåt och 1 månad bakåt.
- [x] Byt uppdateringsschema från var 14:e dag till timvis för dynamiska källor.
- [ ] Inför daglig bevakning av trafikinformationssidor där sådana finns.
- [x] Inför tydlig UI-märkning för avgångar som kommer från live-/datumkälla.
- [ ] Kartlägg och bygg dubbel bevakning för `Polsca` (`Polferries` + `Unity Line`) innan sammanslagning i UI.
- [x] Finnlines-skrapare för fartygsnamn.
- [x] Stena Line Freight-skrapare för fartygsnamn.
- [x] TT-Line-skrapare för fartygsnamn.
- [x] Frontend: svenska tider, överfartskolumn och markering av passerade avgångar.
- [x] Frontend: högerpanel med dagflikar/datum/export/vylägen/rederifilter samt rederiöversikt.
- [x] Frontend: Polsca-normalisering i UI och ruttbaserade fartygsfallbacks.
- [ ] Viking Line API-återupptäckt efter 403 Forbidden.
- [ ] Tidsmatchning med tolerans/fallback för live-ändrade avgångar.
- [ ] Unity Line / POLSCA som egen datumimport i JSON, inte bara UI-normalisering.
- [x] Lägg till Stena Line `Göteborg ↔ Frederikshavn` i datalagret med verifierad tidtabell.
- [x] Frontend: en enda gemensam tabell för `Alla ankomster / avgångar`.
- [x] Frontend: knappstyrd tillämpning av datum/listval/rederifilter.
- [x] Frontend: `Ankomster till Sverige` baseras på verkligt ankomstdatum till svensk hamn.
- [x] Lägg till Finnlines `Malmö ↔ Świnoujście` i datalagret.
- [x] Lägg till saknade TT-Line-riktningar/rutter i datalagret med verifierad tidtabell för `Travemünde ↔ Trelleborg`, `Świnoujście ↔ Trelleborg` och `Klaipėda ↔ Trelleborg`.
- [x] Lägg till aktiv-rutt-registry och kontroll som stoppar saknade aktiva rutter, nedlagda rutter och dubletter.
- [x] Lägg till Bornholmslinjen, Øresundslinjen och Sundbusserne i datalagret/källrapporten.
- [x] Projektstruktur: skapa/uppdatera `docs/`, `archive/`, `temp/`, `exports/`.
- [ ] Kontrollera GitHub Actions efter att fler skrapare kopplats in.

## Historik

### Status och planering före revisionen 2026-10-21

#### Aktuell status


Genomförd huvudombyggnad 2026-05-21. `farjor_data.json` bygger nu ett publiceringsfönster på `idag - 1 månad` till `idag + 3 månader` som `avgangsinstanser`, och `index.html` renderar dessa instanser först när de finns. Veckoschema används därmed som fallback-datakälla i backend i stället för som primär renderkälla i frontend.

Tallinks Tallinn–Stockholm-rutt är nu åter inkopplad i kodbasen för den dynamiska Tallink-hämtningen. `tallink_scraper.py` hämtar nu även `tal ↔ sto`, och UI-fallbacken visar `Baltic Queen` för `Stockholm ↔ Tallinn` även när exakt fartygsrad saknas i en enskild avgång.

Stena Line `Nynäshamn ↔ Ventspils` är nu återlagd både som verifierad veckofallback och som dynamisk live-rutt i Stena-kedjan. Rutten finns därmed i hela publiceringsfönstret i `avgangsinstanser`, inte bara när livefönstret råkar täcka den.

Större ankomstrevision 2026-05-31 är genomförd med [route_registry.py](/Users/jane/Documents/Claude/Projects/Weblänksida/route_registry.py) som körbar källa för aktiva rutter, borttagna rutter och dubblettregler. Kontrollskriptet [check_route_coverage.py](/Users/jane/Documents/Claude/Projects/Weblänksida/check_route_coverage.py) passerar per 2026-07-16 med `67` aktiva publicerade Sverige-rutter i `farjor_data.json`.

Stena Line `Grenaa/Grenå ↔ Halmstad` är rättad till nedlagd och ska inte publiceras. `TT-Line Klaipėda ↔ Karlshamn/Trelleborg` och `Tallink Paldiski ↔ Kapellskär` hålls borta som separata sekundärkällor när samma trafik har en utsedd primärkälla (`DFDS`). Kortlinjerna `Bornholmslinjen Ystad ↔ Rønne`, `Øresundslinjen Helsingør ↔ Helsingborg` och `Sundbusserne Helsingborg ↔ Helsingør` är nu med i data/källrapport; `Color Line Strömstad ↔ Sandefjord` finns fortfarande bara som länkvisare tills exakt datumimport är säker.

Sidan behåller den nya högerpanelen, rederifiltret och den gemensamma tabellvyn, men visar nu också källchippar för live-/datumrader. Dynamiska källor kan bära med sig källmeta och statuskommentarer ända fram till info-rutan per avgång. `farjor.html` är fortsatt redirect till startsidan.

Rederifiltret har nu ett standardval som visar alla publicerade rader utom `Bornholmslinjen`, `Øresundslinjen/Öresundslinjen` och `Sundbusserne`. Dessa kortlinjer finns fortfarande kvar i datan och kan visas genom att välja `Alla rederier (inkl. Bornholmslinjen, Öresundslinjen, Sundbusserne)`.

Excel-exporten har två lägen: en detaljerad rapportexport och en enklare checklist-export som följer sidans kolumnordning, använder aktuellt datum/filter och lägger till kolumner för avbockning och anteckning.

Automationen är nu uppdelad i faktisk driftmodell: timvis uppdatering för dynamiska datumkällor och daglig backfill för hela publiceringsfönstret. Kvarvarande större bevakningspunkter gäller främst separat trafikbevakning från särskilda rederi-sidor, Viking Lines blockerade server-side-källa, `Color Line Strömstad ↔ Sandefjord` som ännu bara är länkvisare och TT-Lines livekälla som ibland nekar/timeoutar i lokal miljö. När en primär livekälla saknas helt för en körning får verifierad reservkälla ligga kvar, men kontrollskriptet varnar om det.

TT-Lines dynamiska källa fungerar åter i GitHub Actions efter en smal transportfallback i [ttline_scraper.py](/Users/jane/Documents/Claude/Projects/Weblänksida/ttline_scraper.py): senaste manuella körningen `26434933146` på `2026-05-26` hämtade `237` TT-Line-avgångar trots att runnern fortfarande misslyckas med vanlig certifikatverifiering mot `www.ttline.com`.

Efter innehållsrevisionen 2026-05-21 visar UI:t tydligare skillnad mellan exakt fartyg och verifierad ruttrotation, mer konsekventa källetiketter (`Live`, `Datum`, `Veckoschema`) och renare info-rutor utan generiska `Källa`- eller revisionsrester i tooltip-text.

TT-Lines tidigare fallbackluckor i grundschemat för `Travemünde ↔ Trelleborg`, `Świnoujście ↔ Trelleborg` och `Klaipėda ↔ Trelleborg` är nu kompletterade i själva genereringskedjan, så att rutterna finns i publiceringsfönstret även utanför det dynamiska 14-dagarsfönstret.

Stena Line prioriteras nu konsekvent route-day-first i det dynamiska fönstret: när officiell livekälla finns för en Stena-rutt på ett visst datum rensas motsvarande veckofallback bort från samma datum/rutt i `avgangsinstanser`.

#### Pågående arbete


- Granska [docs/farjelinjer-kallor.md](/Users/jane/Documents/Claude/Projects/Weblänksida/docs/farjelinjer-kallor.md) mot användarens manuella källbedömning.
- Slutlig visuell QA av den nya instansrenderingen i riktig browser när lokal browser-runtime finns tillgänglig igen.
- Nästa utbyggnad av trafikinformationsspåret så att separata rederisidor kan generera explicita `traffic_notices`, inte bara kommentarer från livekällornas statusfält.
- Separat källa för `Unity Line`/`Polferries` så att `Polsca` kan vara rent visningsnamn och inte lookup-nyckel.
- Viking Lines server-side-källa behöver fortfarande återvalideras eftersom den fortsatt gav `403 Forbidden` i senaste verifierade GitHub Actions-körningen `26434933146`.

#### Problem / blockerare


- `Color Line Strömstad ↔ Sandefjord` är fortsatt länkvisare, inte datuminstanser. Den ska inte flyttas in i huvudtabellen förrän vi har en säker officiell datumkälla eller en verifierad statisk tabell som inte riskerar fel tider.
- `update-timetables.yml` kraschar inte längre på legacy-formatet och TT-Line fungerar åter, men `Viking Line` svarar fortsatt `403 Forbidden` på nuvarande server-side API-anrop.
- TT-Line fungerar i GitHub Actions först efter en smal fallback utan certifikatverifiering när runnern inte kan validera `www.ttline.com`-kedjan. Det är en avgränsad driftmitigering men fortfarande en extern transport-risk om TT-Line ändrar sitt upplägg igen.
- Dedikerade collectors för rederiernas separata trafikinformationssidor finns ännu inte. Nuvarande version kan bära status/kommentar från de livekällor som redan innehåller sådan information, men inte bevaka alla externa trafikbloggar/bulletinsidor.
- `Viking Line` kan fortfarande inte verifieras fullt server-side i denna kedja eftersom senaste bekräftade produktionsbeteende i GitHub Actions fortfarande var `403 Forbidden`.
- Lokal headless-browserautomation kunde inte återanvändas fullt i denna session eftersom Playwright saknar installerad browser-binary i miljön. Innehållsrevisionen verifierades därför via officiella webbkällor, JSON-audit, funktionsprov av tooltip-normalisering och tidigare lokal preview.
- `polsca_datum` är en separat specialkedja med egen period (`2026-05-01` till `2026-11-30`) och innehåller bara `Świnoujście ↔ Trelleborg`, medan `Ystad ↔ Świnoujście` och `Gdańsk ↔ Nynäshamn` fortfarande ligger i statiskt schema.
- `intervall`-datan i JSON är i praktiken oanvänd i rendering och hjälper därför inte dagens tidtabellsvisning trots att den finns i datalagret.
- Veckoschemat innehåller fortfarande vissa manuellt inlagda undantag och parallella varianter. Frontenden deduperar nu de uppenbara fallen, men datalagret kan fortfarande behöva en separat städning senare.
- Vissa schemaundantag ligger fortfarande som veckorader med anmärkning i datalagret. Den här omgången säkrade Viking-specialtiden, men fler undantag kan på sikt behöva samma typ av datumstyrning.
- Unity Line finns inte som egen datumkälla i nuvarande JSON, så full separering eller exakt avgångsimport kräver ny importkedja.
- Exakt dagsdata kan fortfarande saknas för vissa enskilda datum i slutet av det deklarerade dynamiska fönstret även när route-day-prioritering finns på plats. Då återstår veckofallback tills källfönster eller scraper-horisont justeras.
- `route_registry.py` täcker nu publicerade aktiva rutter, men nya eller ändrade färjelinjer kräver fortsatt manuell source-of-truth-kontroll innan de läggs till.

#### Nästa steg


- Låt användaren granska [docs/farjelinjer-kallor.md](/Users/jane/Documents/Claude/Projects/Weblänksida/docs/farjelinjer-kallor.md) och särskilt bekräfta om `Color Line` ska byggas som tabellrad när säker källa hittats.
- Återvalidera eller ersätt Viking Lines nuvarande API-kedja eftersom den fortfarande ger `403 Forbidden` i GitHub Actions.
- Övervaka ett par kommande schemalagda körningar så att TT-Lines nya transportfallback fortsätter leverera stabilt även utan manuell trigger.
- Kör en ny full browser-QA när lokal browser-runtime fungerar igen och kontrollera särskilt tooltipar, rotationsfartyg och källchippar i `In & Ut`-vyn.
- Lägg till separat `traffic_notices`-collector per rederi där officiella trafikmeddelandesidor finns.
- Bygg ut `source_registry` från dokumenterad matris till körbar konfiguration om kommande skript ska styras route-för-route.
- Planera dubbel bevakning för `Polsca` där både `Polferries` och `Unity Line` bevakas separat och sammanfogas först före visning.
- Bygg eller hitta en riktig importkälla för Unity Line/POLSCA-datum så `Świnoujście ↔ Ystad` och `Świnoujście ↔ Trelleborg` inte behöver förlita sig på blandade schema-/fallbackkällor.
- Återupptäck Viking Lines aktuella API eller lägg till en robust server-side fallback.
- Överväg att slå ihop eller avveckla legacy-fälten `fartyg_datum` och `avgangar_datum` när full parity mot `avgangsinstanser` är verifierad.


- 2026-05-31 01:15 CEST: Aktiv-rutt-revision slutförd; `check_route_coverage.py` passerar med 65 aktiva publicerade Sverige-rutter, `Stena Line Grenaa/Grenå ↔ Halmstad` är borttagen som nedlagd, Molslinjen/Sundbusserne-linjerna är tillagda och källrapporten `docs/farjelinjer-kallor.md` är genererad.
- 2026-05-26 07:59 CEST: TT-Line slutverifierades i GitHub Actions; commit `87b5e00` lade till smal TLS-fallback i `ttline_scraper.py`, körning `26434933146` hämtade 237 TT-Line-avgångar trots runnerns certifikatfel och workflowen skrev tillbaka ny data i auto-commit `ab0d639`.
- 2026-05-22 06:12 CEST: Wagenborg togs bort helt ur publicerad JSON och framtida genereringskedja; samtidigt rättades fartygsvisningen så `M/S Eckerö` inte delas på snedstreck och DFDS `Klaipėda ↔ Karlshamn` använder den kortade fallbackrotationen `Luna Seaways / Optima Seaways / RH / NH / ND`.

- 2026-05-21 21:39 CEST: Stena route-day-prioritering infördes i dynamiska fönstret, listans källchips togs bort, standardvyn byttes till `Mot Sverige`, badge-texterna kortades, `Rotation:` togs bort ur fartygskolumnen och `Data:`-tidsstämpeln började visas i svensk tid med cache-busting på JSON-hämtningen.
- 2026-05-21 21:13 CEST: TT-Line-fallbacken flyttades upp i genereringskedjan med verifierade officiella standardtidtabeller för `Travemünde ↔ Trelleborg`, `Świnoujście ↔ Trelleborg` och `Klaipėda ↔ Trelleborg`, och aktuell `farjor_data.json` synkades mot den nya override-modellen.
- 2026-05-21 20:45 CEST: Innehållsrevision efter datuminstans-ombyggnaden genomförd; fartygsfallbacks och källtooltipar normaliserades, exakta datumrader fick komplett källmeta och flera gamla verifieringstexter/anmärkningar städades.
- 2026-05-21 10:56 CEST: Ny datuminstans-baserad version kopplades ihop end-to-end med timvis dynamic refresh, daglig backfill, källmärkning i UI och städad projektstruktur.
- 2026-05-21 10:46 CEST: Dokumentation för ny körmodell lades till i `docs/` och befintligt Actions-workflow kompletterades med manuella bridge-lägen för dynamisk refresh och backfill.
- 2026-05-21 10:30 CEST: Full nulägeskartläggning av tidtabellskedjan genomförd inför planerat omtag av logiken kring live-/datumkällor, veckoschema och trafikinformation.
- 2026-05-20 18:22 CEST: Generell dedupering av veckoschema infördes efter genomgång av flera liknande dublettfall.
- 2026-05-20 18:12 CEST: Viking-specialtid för Helsingfors → Stockholm begränsades till rätt datumintervall.
- 2026-05-20 18:07 CEST: Regressionsfix för label-baserad tidslogik dokumenterad i projektloggen.
- 2026-05-20 16:29 CEST: UI-justering för riktningstider och användarpanel dokumenterad i projektloggen.
- 2026-05-20: Projektlogg skapad efter felsökning av saknade/felaktiga fartygsnamn i listvyn.
