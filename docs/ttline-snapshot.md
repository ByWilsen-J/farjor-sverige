# TT-Line: sparad officiell tidtabell

**Varför:** TT-Lines tidtabellssidor ligger bakom Cloudflare. Från GitHub Actions svarar de
403 med `cf-mitigated: challenge` (bot-utmaning), verifierat 2026-12-12. Utmaningen ska inte
kringgås. PDF:erna under `/globalassets/` svarar däremot 200.

**Lösning:** `data/ttline_snapshot.json` är en ögonblicksbild av TT-Lines officiella
livetidtabell (`https://www.ttline.com/en/freight/timetable/`) för alla nio riktningar.
`update_fartyg.py` använder den bara när liveanropet inte gav några rader. Raderna märks
"TT-Line tidtabell (hämtad ÅÅÅÅ-MM-DD)" och har en trafikkommentar om att senare ändringar
och förseningar inte syns. "TT-Line" står kvar som öppen livekälla i övervakningen.

Hälsokontrollen varnar när bilden är äldre än 21 dagar eller räcker mindre än 28 dagar framåt.

## Förnya (cirka var tredje vecka, ca 5 minuter)

1. Öppna `https://www.ttline.com/en/freight/timetable/` i en vanlig webbläsare.
2. Kör skriptet nedan i webbläsarens konsol (eller be Claude göra det via den inbyggda
   webbläsaren). Det gör samma anrop som sidans sökformulär, varannan dag, med paus mellan
   anropen, och laddar ner `ttline-export.json`.
3. Kör `python3 ttline_snapshot_build.py ttline-export.json --date-from FÖRSTA --date-to SISTA`
   och committa `data/ttline_snapshot.json`.

```js
const tok = document.querySelector('input[name=__RequestVerificationToken]').value;
const routes = ["TRA;TRE","TRE;TRA","ROS;TRE","TRE;ROS","SWI;TRE","TRE;SWI","TRA;KAR","KAR;TRA","ROS;KAR"];
const days = 92, out = {};
for (const route of routes) {
  out[route] = [];
  for (let i = 0; i <= days; i += 2) {
    const d = new Date(Date.now() + i * 864e5).toISOString().slice(0, 10);
    const body = new URLSearchParams({route, sdate: d, Language: 'en', IsHomepageMode: 'False',
      IsFreightMode: 'True', ExcludedHarbours: '', __RequestVerificationToken: tok});
    const html = await (await fetch('/sailing/info/', {method: 'POST', body,
      headers: {'Accept': 'text/html, */*', 'X-Requested-With': 'XMLHttpRequest'}})).text();
    const doc = new DOMParser().parseFromString('<table>' + html + '</table>', 'text/html');
    for (const tr of doc.querySelectorAll('tr')) {
      const td = [...tr.querySelectorAll('td')].map(c => {
        const a = c.querySelector('abbr');
        return a && a.title ? `${a.title} [${c.textContent.trim()}]` : c.textContent.replace(/\s+/g, ' ').trim();
      });
      if (td.length >= 4) out[route].push([td[0], td[1], td[2], td[3], td[6] || '']);
    }
    await new Promise(r => setTimeout(r, 250));
  }
}
const a = document.createElement('a');
a.href = URL.createObjectURL(new Blob([JSON.stringify(out)], {type: 'application/json'}));
a.download = 'ttline-export.json'; a.click();
```

Passagerar- och fraktläget gav samma avgångar vid kontroll 2026-12-12; fraktläget används.

## Schemalagd förnyelse (från 2027-01-01)

Två schemalagda Claude-uppgifter, den 1:a och 15:e varje månad:

1. **"TT-Line: exportera tidtabell (Mac)"**, kl. 19.47 på Janes Mac. Kör exporten i den
   inbyggda webbläsaren (ingen kringgång av Cloudflare; vid utmaning avbryts körningen med
   avisering), för över den enligt avsnittet nedan och sparar `ttline-export.json` i Dropbox
   `/10_Claude_Project_Files/Farjor-Sverige/ttline-export/ttline-export_ÅÅÅÅ-MM-DD.json`
   (eller uppdelad i `.partN.json` plus `.sha256`). Den körningen kan inte pusha.
2. **"TT-Line: bygg och pusha tidtabell"**, kl. 21.17 i molnet med repot kopplat. Hämtar
   exporten från Dropbox, kontrollerar SHA-256, kör `ttline_snapshot_build.py` och
   `check_route_coverage.py` och pushar `data/ttline_snapshot.json` plus en rad i
   `project-log.md` till main. Saknas exporten eller avviker datan skickas en avisering i
   stället.

Första fullständiga körning: 2026-12-16 (manuell). 1 317 avgångar, 2026-12-16–2027-03-19.

## Överföring från webbläsaren till molnmiljön (schemalagd körning)

Exporten (~120 kB) är för stor för att föras över i ett stycke från den inbyggda
webbläsaren. Den förs därför över i kompakt form, i delar, och kontrolleras med SHA-256.

1. **Kör exportskriptet i bakgrunden.** Lägg resultatet i `window.__tt` (`{done, n, err, out}`)
   i stället för att ladda ner en fil, och kontrollera `done` och `n` med några minuters
   mellanrum (423 anrop, ca 4 min). Avbryt vid svar som inte är 200 (`if (!resp.ok) throw …`).
2. **Ta bort exakta dubbletter per riktning.** Svaret täcker dagen före och efter, så
   ungefär en tredjedel av raderna förekommer två gånger. (`ttline_snapshot_build.py` tar
   också bort dubbletter, men steget minskar mängden som ska föras över.)
3. **Koda kompakt i sidan.** En rubrikrad per riktning, `#TRA;TRE|Travemünde - Trelleborg`,
   och sedan en rad per avgång: `MMDDHHMM` för avgång, `MMDDHHMM` för ankomst och fartygets
   kod, t.ex. `1216220012170700NH`. Vid `Old: … New: …` används Old-tiden, som i
   `ttline_snapshot_build.py`. Statusfältet tas inte med, eftersom bygget inte använder det.
   Räkna ut SHA-256 för hela texten och spara den i `window.__ttc`.
4. **Hämta texten i delar** om ca 12 700 tecken (`window.__ttc.slice(…)`), tillsammans med
   SHA-256 för varje del. Spara delarna som filer i molnmiljön och kontrollera dem med
   `sha256sum`, både var för sig och sammanslagna. Fortsätt bara om alla summor stämmer.
5. **Återskapa exporten i molnmiljön** utanför repot:
   `python3 ttline_export_rebuild.py del1.txt del2.txt … --sha256 <summa från sidan> -o ttline-export.json`
   Skriptet kontrollerar summan, att alla nio riktningar finns och att varje rad är giltig.
   *Skriptet ligger 2026-12-16 ännu bara i Janes Claude-mapp på Macen och läggs in i repots
   rot (bredvid `ttline_snapshot_build.py`) när det har granskats.*
   Kör sedan `ttline_snapshot_build.py` som vanligt.

Kända fartygskoder finns i skriptet (AK, HF, MP, ND, NH, PP, RH, TB, TS, TT = Kombi-Schiffe).
En okänd kod stoppar återskapandet. Lägg då till en rad `!KOD=Fartygsnamn` först i den
kompakta texten, med namnet från sidans `abbr`-titel.

Oprövat (2026-12-16): om exportskriptet hinner klart inom ett enda verktygsanrop; det kördes
i bakgrunden direkt. `ttline_export_rebuild.py` har testats mot kvällens överföring (byte för
byte samma export, samma 1 317 avgångar) men ännu inte i en schemalagd körning från början
till slut.

## Reservschema

Om bilden saknas används veckoschemat i `verified_schema_overrides.py`. För Trelleborg ↔
Travemünde är det TT-Lines *Standard Timetable 2027* v.3–12 (2027-01-18–2027-03-28).
Standardtidtabellen är en rekommendation: 20 av 54 dagar Trelleborg → Travemünde avvek
från livetidtabellen 2027-01-18–2027-03-12 (oftast 30–60 min, t.ex. onsdag 13:30/17:00
i stället för 12:30/16:00). V.52 2026–v.2 2027 är helgtidtabell utan PDF och saknar reserv.
