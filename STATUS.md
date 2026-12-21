# Färjor Sverige – status

Senast uppdaterad: 2026-12-21

Kort ingång till projektet. Detaljer, beslut och historik förs i [project-log.md](project-log.md), arbetsregler i [AGENTS.md](AGENTS.md).

## Mål
Statisk webbsida med färjetidtabeller till och från Sverige: https://farjor.axling.nu

## Läge
Live. Data uppdateras varje timme av GitHub Actions. TT-Line går på en sparad officiell tidtabell som förnyas den 1:a och 15:e.

## Nästa steg
- TT-Line: hitta en godkänd väg till livedata (till exempel fråga TT-Line Freight).
- Finnlines: GraphQL-källan nekas fortfarande, webbkällan används.
- DFDS Karlshamn–Klaipėda: byt till 2027 års tidtabell när den publiceras.

## Filer
- `farjor_data.json` är större än 5 MB. Godkänt undantag (2026-12-21), eftersom sajten läser den.
- Tunga filer: Dropbox `/10_Claude_Project_Files/Farjor-Sverige/`.
