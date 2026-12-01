# Bouwblok R — Laadsnelheid en responsieve afbeeldingen
Datum: 1 december 2026  
Omgeving: https://bjk.hellemons.tech/ (testprototype, **niet** de bestaande officiële BJK-website)  
Code/afbeeldingen: commit `aaaf161302857ca6d4c1b03e23c496aeb3f0cb3d`  
Render-deployment: `dep-dc7hofetlv9c738d95pg` — live

## Doel

De BJK-testwebsite lichter maken op mobiele schermen zonder bestaande kampfoto's artistiek te wijzigen, zonder onbevestigde inhoud toe te voegen en zonder de interactieve websiteonderdelen te beïnvloeden.

## Nulmeting (vers browserprofiel, mobiel, 390 CSS-pixels, DPR 1)

De startpagina vroeg vóór deze optimalisatie zes afbeeldingsbestanden op bij de eerste netwerkmeting, waarvan één foto van de **verborgen** kampdetailpagina:

| Foto | Oorspronkelijk aangevraagd | Bytes |
|---|---|---:|
| Hero-kamp | `hero-kamp.webp` (1180×800) | 111.952 |
| Team-spel (verborgen detailpagina) | `team-spel.webp` (720×520) | 63.010 |
| Buiten-spelen | `buiten-spelen.webp` (720×520) | 30.988 |
| Creatief | `creatief.webp` (720×520) | 42.884 |
| Kampvuur | `kampvuur.webp` (720×520) | 31.972 |
| Feestavond | `feestavond.webp` (720×520) | 27.518 |
| **Totaal** | | **308.324 bytes** |

De bronbestanden waren al WebP. Een kleinere resolutie is daarom zinvoller dan alleen een andere bestandsindeling.

## Uitgevoerde optimalisaties

1. **Elf responsieve WebP-varianten** van de bestaande foto's aangemaakt, met behoud van het oorspronkelijke beeld:
   - `hero-kamp-480.webp` en `hero-kamp-800.webp`
   - 480px-varianten van `buiten-spelen`, `creatief`, `kampvuur`, `feestavond`, `team-spel`, `samen-plezier`, `gitaaravond`, `maaltijd` en `busreis`.
2. Responsieve `srcset`- en `sizes`-attributen toegevoegd bij de vaste foto's en de dynamisch gegenereerde kampkaarten. De originele WebP's zijn behouden als grotere variant / fallback.
3. De foto van de aanvankelijk verborgen detailpagina krijgt `loading="lazy"` zodat deze niet reeds op de homepage wordt opgevraagd.
4. Afbeeldingen buiten het logo kregen `decoding="async"` waar dat nog ontbrak.
5. Bij het ingesloten BJK-logo zijn de intrinsieke afmetingen (240×124) toegevoegd om de layout stabieler te maken.
6. Fotovelden die later via JavaScript worden gewijzigd (kampdetail, terrein) kregen bewust **geen statische srcset** mee: dat voorkomt dat na de keuze voor een andere foto nog een oude srcset-afbeelding wordt weergegeven.

## Hercontrole op de gepubliceerde testsite

Een nieuw browserprofiel bij 390px / DPR 1 vroeg nu initieel alleen deze vijf WebP's op:

| Foto | Opgevraagd bestand | Bytes |
|---|---|---:|
| Hero-kamp | `hero-kamp-480.webp` | 29.056 |
| Buiten-spelen | `buiten-spelen-480.webp` | 21.516 |
| Creatief | `creatief-480.webp` | 28.780 |
| Kampvuur | `kampvuur-480.webp` | 21.432 |
| Feestavond | `feestavond-480.webp` | 20.130 |
| **Totaal** | | **120.914 bytes** |

**Verschil:** 187.410 bytes minder, circa 60,8% reductie van de bij de eerste paginalading opgevraagde **afbeeldingsdata** in dit specifieke testsituatie. Dit is geen 60,8% reductie van de volledige paginagrootte, laadtijd of Largest Contentful Paint.

Bij een toestel met hogere pixelverhouding kan de browser terecht een grotere en scherpere variant kiezen; de besparing varieert daardoor per apparaat.

### Functionele en technische checks

- Alle **11 nieuwe bestanden** leveren HTTP 200 met content-type `image/webp`.
- **17 routes × 3 scherminstellingen = 51 controles**: 320px/DPR 1, 390px/DPR 2 en 1280px/DPR 1.
- Geen horizontale document-overflow in deze combinaties.
- Geen kapotte geladen foto's, ontbrekende assets of onbehandelde JavaScript-fouten in deze browsercontroles.
- Het mobiele menu sluit met Escape.
- De dynamische kampkaart opent nog steeds de juiste detailpagina; de detailfoto wordt op de actieve pagina geladen.
- De terreinillustratie wisselt nog steeds van foto en toelichting bij de knoppen `Spel & activiteiten` en `Samenkomen`.
- De twee openbare feedbackformulierlinks zijn ongewijzigd.

## Beperkingen en vervolg

- **Geen betrouwbare Core Web Vitals-claim:** voor een conclusie over werkelijke snelheid en gebruikerservaring zijn herhaalde, gecontroleerde Lighthouse- en veldmetingen nodig (LCP, CLS, INP), inclusief echte toestellen en netwerkvertragingen.
- De HTML bevat nog de CSS en JavaScript direct in het bestand. Splitsing, minificatie of betere browsercache-instellingen kan later afzonderlijk worden afgewogen en getest; de huidige statische hosting stuurt als richtlijn `Cache-Control: public, max-age=0, s-maxage=300` (op moment van inspectie).
- Ouders, vrijwilligers en bestuur moeten inhoud, navigatie en gebruiksgemak nog beoordelen.
- Het ontwerp blijft een prototype met fictieve 2027-kampgegevens en zonder echte aanmelding, betaling of privégegevensopslag.

**Conclusie:** de mobiel geladen afbeeldingenset is aantoonbaar lichter, terwijl de geteste interactieve functies intact blijven. De officiële bestaande BJK-website is niet aangepast.
