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

## Reservschema

Om bilden saknas används veckoschemat i `verified_schema_overrides.py`. För Trelleborg ↔
Travemünde är det TT-Lines *Standard Timetable 2027* v.3–12 (2027-01-18–2027-03-28).
Standardtidtabellen är en rekommendation: 20 av 54 dagar Trelleborg → Travemünde avvek
från livetidtabellen 2027-01-18–2027-03-12 (oftast 30–60 min, t.ex. onsdag 13:30/17:00
i stället för 12:30/16:00). V.52 2026–v.2 2027 är helgtidtabell utan PDF och saknar reserv.
