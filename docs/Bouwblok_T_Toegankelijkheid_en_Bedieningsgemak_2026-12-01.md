# Bouwblok T — Toegankelijkheid en bedieningsgemak

**Datum:** 1 december 2026  
**Omgeving:** https://bjk.hellemons.tech/ — BJK Website 2.0-testprototype, niet de officiële bestaande website  
**Implementatiecommits:** `39b0061e901e8dd3c40ff58d5860641c07ae2250` en `dfec974409d3af0c8db639c7e6c30a8f3a968fef`  
**Render-deployment:** `dep-dc7i5v17lnhs73a9abdg` — live

## 1. Opzet en scope

Bouwblok T is gericht op toetsenbordgebruik, contrast van kleinschalige teksten, begrijpelijke bediening van de beheerpreview, koppenstructuur en behoud van leesbaarheid bij vergroting. Er zijn geen officiële kampgegevens, beheerrechten, inschrijvingen, betalingen of persoonsgegevens toegevoegd. De huidige officiële BJK-website is ongemoeid gelaten.

Controles zijn uitgevoerd met Chromium/Playwright in een geïsoleerde browser, aangevuld met **axe-core 4.10.3** met de A/AA-tags van WCAG 2.0, 2.1 en 2.2. Het betreft een **geautomatiseerde steekproef op alle 17 routes**, niet een formele of volledig handmatige WCAG 2.2-audit.

## 2. Vastgestelde knelpunten vóór de correcties

- **Overslaan van navigatie:** de knop `Direct naar de inhoud` veranderde de hash naar `#main-content`. De single-page-router herkende dat niet als route en schakelde bij gebruik vanaf bijvoorbeeld `#ouders` onbedoeld terug naar `#home`. Dat is in de browser vóór de fix gereproduceerd.
- **Contrast:** op verschillende schermen werden lichtblauwe of grijsblauwe kleine teksten door axe aangemerkt als onvoldoende contrastrijk. Voorbeelden: een `.eyebrow` rond 4,3–4,45:1 op lichtblauw, agendadetails rond 3,93:1, ANBI-statusregels rond 3,94:1.
- **Tekstvergroting:** bij 320px schermbreedte en een gesimuleerde 200% basislettergrootte ontstond horizontale overloop op 16 van de 17 routes. Dit was geen officiële browser-zoomtest maar een gerichte stress-test voor tekstafmetingen.
- **Koppenstructuur:** het kampenoverzicht en de beheerpreview gingen rechtstreeks van H1 naar H3 zonder tussenliggende H2.
- **Beheerbediening:** geselecteerde beheeronderdelen waren alleen door een CSS-klasse aangegeven; er was nog geen betrouwbare `aria-pressed`-status.
- **Groepsnamen:** acht generieke `div`-elementen droegen een `aria-label` maar hadden geen expliciete semantische rol. Axe gaf daarvoor een inconclusieve `aria-prohibited-attr`-controle.

## 3. Uitgevoerde correcties

1. **Skip-link:** klik-/Enter-afhandeling brengt focus rechtstreeks naar de H1 van de **huidige** pagina, zonder de route-hash te veranderen. De actieve kop krijgt waar passend een zichtbare toetsenbordfocusrand.
2. **Hoger tekstcontrast:** een donkerdere blauwtint voor kleine categorie-/sectielabels en donkerdere teksttinten voor agenda, ANBI, historie, organisatie en vrijwilligerspagina.
3. **Mobiele tekstvergroting:** met gerichte `min-width:0`, `max-width:100%` en `overflow-wrap:anywhere` voorkomen we overloop door lange labels, zonder tekst af te knippen. ANBI-statuslabels mogen nu over meerdere regels lopen.
4. **Logische koppen:** twee visueel verborgen H2-koppen toegevoegd om de hierarchie voor hulpsoftware op het kampenoverzicht en de beheerpreview te herstellen.
5. **Status beheerpreview:** vijf beheerkeuzeknoppen hebben nu `aria-controls`, een initiële `aria-pressed`-status en een dynamische status-update bij wisselen.
6. **Semantische groepen:** de acht benoemde groepen zonder rol (o.a. kampgalerij, agenda-filters, organisatieoverzicht, feedbackkeuze) hebben nu `role="group"` gekregen.
7. Geen veranderingen in de externe feedbackformulieren of in de privacyafspraken en de fictieve kampgegevens.

## 4. Controle op de gepubliceerde testsite

### Functioneel / reflow

- **Skip-link vanaf `#ouders`:** na Enter blijft de URL-hash `#ouders`, de pagina blijft `page-ouders` en de focus staat op de H1 `Goed voorbereid op kamp`.
- **Vergrote tekst bij 320px:** 17 routes getest op 100% en op gesimuleerde 200% basislettergrootte: **34 van 34 route-/tekstcombinaties** binnen de documentbreedte, zonder horizontale overloop.
- **Beheerkeuze:** bij het selecteren van `Aanlevering 2027` schakelt `aria-pressed` van de nieuwe keuze naar `true`, wordt de vorige `false` en verschijnt het gekozen paneel.
- Geen onbehandelde JavaScript-fouten bij deze hertest.
- Controle op de laatste code: 12 `div`-groepen met een label hebben nu een expliciete groepsrol; **0** overgebleven gelabelde `div`-elementen zonder rol.

### Automatische WCAG-checks

Na publicatie van de laatste codeversie zijn **alle 17 routes** opnieuw gecontroleerd met axe-core 4.10.3 onder de tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa` en `wcag22aa`.

- **0 door de tool vastgestelde overtredingen** in deze geautomatiseerde tests.
- **0** resterende inconclusieve `aria-prohibited-attr`-bevindingen.
- **17 routes** hebben nog inconclusieve `color-contrast`-onderdelen. Het gaat onder meer om kleurverlopen (de tool kan de achtergrond dan niet betrouwbaar bepalen), niet om bewezen contrastfouten. Deze onderdelen vragen visuele of handmatige controle.

## 5. Wat nog niet is aangetoond

De bovenstaande resultaten zijn **geen bewijs van volledige WCAG 2.2 AA-conformiteit**. Voor een productie-acceptatie zijn aanvullend nodig:

- Handmatige contrastcontrole op gradientachtergronden, overlays en foto's.
- Echte toetsenbord- en focuslooptests van alle individuele toestanden, inclusief dynamische filters, formulieren en modale ervaringen wanneer die later bestaan.
- Screenreaderproeven met VoiceOver (iOS/macOS) en TalkBack (Android), eventueel NVDA/JAWS op Windows.
- Browserzoom tot 200% en 400% op echte of representatieve schermen (de 200%-test hier vergrootte de basislettergrootte, niet de volledige browser).
- Test op tekstafstand, 320 CSS-pixels reflow onder werkelijke 400% zoom, zichtbaarheid van focus en kleurafhankelijkheid.
- Onafhankelijke doelgroepbeoordeling door ouders, vrijwilligers en het team. Hun feedback kan aanvullende, niet-technische gebruiksproblemen zichtbaar maken.
- Externe Jotform-formulieren vergen ook een eigen toegankelijkheids- en privacycontrole; deze scan betrof de BJK-testwebsite zelf.

## Conclusie

Bouwblok T heeft zes soorten concrete toegankelijkheids-/bedieningsproblemen gecorrigeerd en is gepubliceerd. Op de 17 gerenderde routes zijn **geen geautomatiseerde WCAG A/AA-overtredingen** gevonden na de laatste wijziging. Openstaande punten zijn expliciet gescheiden van deze technische hertest; een formele conformiteitsclaim wordt **niet** gedaan.
