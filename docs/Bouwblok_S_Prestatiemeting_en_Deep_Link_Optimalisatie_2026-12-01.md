# Bouwblok S — Prestatiemeting & direct-linkoptimalisatie

**Datum:** 1 december 2026  
**Testomgeving:** https://bjk.hellemons.tech/ — afzonderlijk ontwerp-/testprototype, niet de officiële BJK-website  
**Technische wijzigingscommits:** `5fc73996d1adb42d5f9f788ef5f27f797d2a26f5`, `336139ed7b9f02df656bf436ce831c5bb17a52f0` en `637a10f233e8cf9a95f534cbdec8b6b7115d15fd`  
**Laatste publicatie:** Render `dep-dc7i0ku7bikc73fq5hpg` — live.

## Doel

De bestaande BJK Website 2.0-testsite objectief meten, onnodige gegevensoverdracht opsporen en aantoonbare optimalisaties doorvoeren. BJK-inhoud, formulieren, echte inschrijvingen, betaling en bestaande officiële website zijn buiten scope.

## 1. Meetmethode en grenzen

De openbare Google PageSpeed Insights-API gaf HTTP 429: *quota exceeded* (`Queries per day` voor de gekoppelde API-consument). Daarom kon **geen officiële Lighthouse-score** of Google-rapport worden verkregen.

In plaats daarvan is een geïsoleerde Chromium-browser via CDP gebruikt, met een verse browsercontext per meting, uitgeschakelde browsercache, `PerformanceObserver` voor Largest Contentful Paint (LCP) en Cumulative Layout Shift (CLS), en de browser Performance API voor First Contentful Paint (FCP), netwerk-/navigatietiming en resources.

Mobiel: 390 × 844 CSS-pixels, DPR 1, circa 150 ms netwerkvertraging, 210.000 bytes/seconde gesimuleerde downloadcapaciteit en CPU-vertraging 4×.  
Desktop: 1366 × 900 CSS-pixels, DPR 1, circa 40 ms netwerkvertraging, 1.250.000 bytes/seconde gesimuleerde downloadcapaciteit en CPU-factor 1×.

**Het zijn labobservaties in de gekozen omgeving, niet gecertificeerde Lighthouse- of veld-Core-Web-Vitals-scores.** Netwerk, geografie, cache, werkelijke browser-/toestelconfiguratie en aantal herhalingen beperken de generaliseerbaarheid. INP is niet zinvol vast te stellen zonder representatieve gebruikersinteracties.

## 2. Prestatie-nulmeting homepage (na Bouwblok R, vóór Bouwblok S)

| Proef | Simulatie | FCP | LCP | CLS | HTML-overdracht |
|---|---|---:|---:|---:|---:|
| Mobiel 1 | Mobiel (4× CPU, 150 ms, 210 kB/s) | 340 ms | 1.048 ms | 0,001493 | 60.050 B |
| Mobiel 2 | Idem | 312 ms | 976 ms | 0,001493 | 60.050 B |
| Mobiel 3 | Idem | 412 ms | 1.100 ms | 0,001493 | 60.050 B |
| Desktop 1 | Desktop (1× CPU, 40 ms, 1,25 MB/s) | 248 ms | 420 ms | 0 | 60.050 B |
| Desktop 2 | Idem | 112 ms | 356 ms | 0,000691 | 60.050 B |

De homepagefoto `IMG.hero-photo` was in alle vijf runs het LCP-element. Tijdens deze proeven zijn geen ongevangen JavaScript-fouten of gemeten lange taken vastgesteld.

**Observatie:** geen directe aanleiding om de hoofdstructuur of het ontwerp drastisch te wijzigen op basis van deze beperkte labmetingen; de feitelijke laadsnelheid is van meer factoren afhankelijk.

## 3. Gevonden optimalisatiekans: onnodige foto's bij directe links

Bij het rechtstreeks openen van andere routes, zoals `#feedback` of `#detail`, werd aanvankelijk de homepage kort als startpagina geparst. De browser startte daardoor reeds het ophalen van de hero en galerie van de (daarna verborgen) homepage. Dit veroorzaakte onnodige netwerkbelasting.

**Uitgevoerd:**
- Een vroeg script markeert directe links die niet naar `#home` gaan.
- Totdat de router de juiste pagina toont, wordt de homepage voor deze directe links verborgen.
- De hero is `loading="lazy"` geworden; op een normale homepage laadt de foto alsnog automatisch.
- De router ruimt de tijdelijke marker op nadat de gekozen route actief is.
- Op detail- en terreinpagina's worden responsieve `srcset`-varianten per geselecteerde foto **dynamisch** bijgewerkt, zodat niet per ongeluk de vorige kampfoto wordt getoond.

**Browserhercontrole na publicatie van de eerste twee wijzigingen:**
- Direct `#feedback`: **0 gedownloade afbeeldingsresources** op de eerste pagina (voorheen vijf onnodige homepagefoto's).
- Direct `#ouders`: alleen de eigen ouderfoto `samen-plezier-480.webp`.
- Direct `#kampen`: drie passende kampkaartfoto's, geen homepagegalerij.
- Direct `#detail`: de relevante 480px-detailfoto en twee zichtbare 480px-galerijfoto's; geen homepagefoto's.
- Klik vanuit `#feedback` op het BJK-logo: homepage zichtbaar en hero wordt correct geladen.
- Dynamische wissel van Kamp A naar Kamp B: bijbehorende `samen-plezier-480.webp` verschijnt correct.
- Interactieve kampterreinzone 'Spel & activiteiten': juiste geselecteerde zone, foto `team-spel-480.webp` en `aria-pressed=true`.
- Geen browser-`pageerror` en geen HTTP 4xx/5xx op gebruikte afbeeldingsassets bij de uitgevoerde controles.

## 4. Bijcontrole op layoutverschuiving (CLS) bij deep links

Een nadere meting onthulde een neveneffect van het vroege verbergen van de homepage: de voettekst kon eerst onder een tijdelijk leeg hoofdgedeelte verschijnen en vervolgens naar beneden springen nadat de juiste pagina zichtbaar werd. In een beperkte mobiele deep-linkmeting was de CLS toen circa **0,135**, hoofdzakelijk toegeschreven aan de voettekst (een individuele shift van 0,1339).

**Correctie:** voor deze zeer korte initiële fase wordt ook de voettekst verborgen; zodra de router de juiste pagina heeft geactiveerd, wordt de tijdelijke CSS-class verwijderd en is de voettekst gewoon beschikbaar.

In een geïsoleerde browserproef met exact deze CSS-correctie was CLS **0** op de directe feedbackpagina; het formulier bleef zichtbaar en er werden nog altijd geen homepagefoto's gedownload. De fix is daarna op de testsite gepubliceerd (`637a10f...`). De definitieve gepubliceerde variant verdient nog een onafhankelijke herhaalde CLS-meting wanneer browsercapaciteit beschikbaar is; de lokale/proefmeting is geen garantie voor ieder toestel.

## 5. Overige routeobservaties

Vóór deze wijzigingen is ook de directe routeopening van `#kampen`, `#detail`, `#ouders`, `#feedback` en `#beheer` onder mobiele simulatie gemeten. In alle gevallen was de juiste pagina actief en waren er geen ontbrekende assets of scriptfouten. De gemeten LCP verschilde per route, onder meer omdat de detailfoto zelf het grootste zichtbare element werd.

Na de dynamische foto-optimalisatie lag LCP in twee mobiele, gesimuleerde direct-`#detail`-proeven rond 1,12 seconden. **Deze meting vond plaats vóór de uiteindelijke CLS-correctie** en is daarom geen representatieve eindscore van de laatste versie.

## 6. Vervolg en open controles

1. **Echte Lighthouse/PageSpeed-run** op een later moment of via een lokale Lighthouse-installatie: performance, accessibility, best practices, SEO. Er is nu geen geverifieerde Lighthouse-score.
2. **Bevestig de CLS-correctie** met herhaalde metingen van de definitieve gepubliceerde versie op mobiele deep links.
3. **Veldmetingen en echte toestellen** (Android Chrome en iPhone Safari), met realistische netwerkomstandigheden en optioneel 200% zoom.
4. **INP / interacties** meten bij realistische workflows (filteren, kampdetails, terreinselectie, mobiele menu).
5. **Aanvullende analyse** van CSS/JS-opbouw (nu inline, voor een simpel prototype verdedigbaar) en browsercache-instellingen bij migratie naar productie.

### Conclusie

De testsite laat in een beperkte gecontroleerde browseromgeving lage FCP- en LCP-waarden zien. Bouwblok S vermindert aantoonbaar overbodige foto-downloads bij directe links en houdt wisselende beelden responsief. De ontdekte CLS-regressie is in een afzonderlijke proef verholpen en de correctie gepubliceerd. **Er worden geen veld-Core-Web-Vitals of Lighthouse-scores geclaimd** en de officiële BJK-website is ongemoeid gelaten.
