# Blocket Categories Reference

Category hierarchy for Blocket.se Torget listings. Use this to suggest values for the `category_group`, `huvudkategori`, `underkategori`, and `produktkategori` fields in the listing JSON.

**Important:** The script uses flexible text matching, so values don't need to be exact. Partial matches and word overlap work. The actual dropdown options are read live from the page.

## Huvudkategori (top-level dropdown)

These are the actual values in Blocket's Huvudkategori dropdown as of Feb 2026:

- Affarsverksamhet
- Bygg och tradgard
- Djur och tillbehor
- Elektronik och vitvaror
- Fordonstillbehor
- Foraldrar och barn
- Klader, kosmetika och accessoarer
- Konst och antikt
- Mobler och inredning
- Sport och friluftsliv
- Underhallning och hobby

## Underkategori examples (appear after selecting Huvudkategori)

### Elektronik och vitvaror
- Datorer
- Foto och video
- Hushallsapparater
- Ljud och bild
- Personvard
- Telefoner och tillbehor
- TV-spel och spelkonsoler
- Vitvaror
- Ovrig elektronik

### Klader, kosmetika och accessoarer
- Damklader
- Herrklader
- Barnklader
- Skor
- Vaskor
- Accessoarer
- Kosmetika och parfym
- Klockor

### Mobler och inredning
- Soffor och fatoljer
- Bord
- Stolar
- Forvaring
- Sangar och madrasser
- Textil och mattor
- Belysning
- Ovrig inredning

### Sport och friluftsliv
- Cyklar och tillbehor
- Traning och fitness
- Vintersport
- Vattensport
- Friluftsliv och camping
- Ovrig sport

### Underhallning och hobby
- Musikinstrument och studio
- Bocker och tidningar
- Film, musik och spel
- Samlarforemal
- Ovrig hobby

## Produktkategori examples (appear after selecting Underkategori)

### Foto och video
- Hybridkameror
- Kameravalskor
- Kompaktkameror
- Objektiv
- Systemkameror
- Videokameror
- Ovrig fotoutrustning

## Category Selection Guidelines

Map the item to the JSON fields like this:

| Item type | category_group | huvudkategori | underkategori |
|-----------|---------------|---------------|---------------|
| Camera lens | Elektronik | Foto och video | Objektiv |
| Phone | Elektronik | Telefoner och tillbehor | (varies) |
| TV/speakers | Elektronik | Ljud och bild | (varies) |
| Laptop | Elektronik | Datorer | (varies) |
| Sofa | Mobler | Soffor och fatoljer | - |
| Clothes | Klader | Dam/Herr/Barnklader | (varies) |
| Watch | Klader | Klockor | - |
| Bike | Sport | Cyklar och tillbehor | (varies) |
| Guitar | Underhallning | Musikinstrument | (varies) |
| Books | Underhallning | Bocker och tidningar | - |
| Baby items | Foraldrar | (varies) | (varies) |
| Tools | Bygg | (varies) | (varies) |

The `category_group` field is matched against the Huvudkategori dropdown using word overlap, so short values like "Elektronik" or "Mobler" work fine.

When uncertain, prefer the more specific subcategory. The script reads live options from the page, so even if these values are outdated, close matches will work.
