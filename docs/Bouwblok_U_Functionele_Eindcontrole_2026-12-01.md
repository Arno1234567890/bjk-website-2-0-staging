# Bouwblok U — Functionele eindcontrole van de BJK Website 2.0-testsite

**Datum:** 1 december 2026  
**Geteste omgeving:** https://bjk.hellemons.tech/ — afzonderlijk prototype, **niet** de bestaande officiële BJK-website  
**Geteste code:** `dfec974409d3af0c8db639c7e6c30a8f3a968fef` (Bouwblok T; laatste geteste wijzigingscommit)  
**Doel:** functionele regressietest uitvoeren voordat de inhoudelijke opmerkingen van team en bestuur worden beoordeeld. Geen nieuwe functies, persoonsgegevens of ongeaccordeerde gegevens publiceren.

## 1. Breedte- en routecontrole

**17 routes × 4 schermbreedtes = 68 pagina-/schermcombinaties** gecontroleerd bij 320, 390, 768 en 1280 CSS-pixels.

- Op alle 68 combinaties was de juiste pagina actief en een H1 aanwezig.
- Geen horizontale documentoverloop.
- Geen kapotte geladen afbeeldingen.
- Geen onbehandelde JavaScript-fouten of mislukte BJK-assets.
- Het automatische onderzoek registreerde aanvankelijk drie “lege” links in gesloten `<details>`-bronvermeldingen op de geschiedenispagina. Nadere controle van de broncode en de daadwerkelijke tekstinhoud bevestigde dat deze links **wel een beschrijvende linktekst** bevatten. Dit is een test-/detectieartefact, geen vastgestelde websitefout.

## 2. Functionele controles

Er zijn **47 afzonderlijke functionele checks** uitgevoerd over drie scripts, met correctie van twee aanvankelijk onjuiste testverwachtingen.

### Kampen en aanmeldroute (fictieve gegevens)
- Selectie van voorbeeldgeboortejaar 2019 op de homepage filtert correct naar drie demo-kampen (B, C en D).
- De knop naar het kampenoverzicht neemt het gekozen geboortejaar mee.
- Filter wissen geeft alle vijf fictieve kampen terug.
- Kamp C en Kamp F kunnen in de vergelijking worden geselecteerd.
- Kamp B opent correct naar de detailpagina en de demonstratie van aanmelden.
- Geboortejaar leeg: duidelijke waarschuwing.
- Geboortejaar passend bij het geselecteerde fictieve open kamp: demonstratie vervolgstap verschijnt.
- Volle demo-kampstatus voorkomt verdergaan en toont fictieve alternatieven.

**Verduidelijking testverwachting:** De eerste test verwachtte ten onrechte twee kampen voor geboortejaar 2019. Volgens de bestaande demonstratiegegevens vallen **drie** kampen binnen die grens. Na controle van de brondata en gerichte herhaling zijn beide checks correct geslaagd. Er is geen sitewijziging nodig.

### Navigatie en toegankelijkheid
- Mobiel menu opent, sluit met Escape en herstelt focus op de menuknop.
- `Direct naar de inhoud` laat de huidige `#kampen`-route ongemoeid en richt focus op de H1.
- Navigatie via `Voor ouders` en `aria-current="page"` werkt.
- Vorige/volgende browserpagina werkt en herstelt de route.
- Een vraag vanuit de oudersectie opent het juiste FAQ-onderdeel.
- De vrijwilligersdemonstratie kan de rol EHBO selecteren.

### Agenda, kamplocatie en downloads
- Het agenda-filter “Vrijwilligers” toont precies één fictief voorbeeld en meldt `aria-pressed=true`.
- De kampkeuze voor downloads toont correct Kamp D en legt uit dat bestanden nog niet zijn vrijgegeven.
- De interactieve terreinzone `Spel & activiteiten` toont de corresponderende uitleg.
- Er zijn geen werkende echte downloadbestanden als definitief gepresenteerd.

### Contact, enquêtes en beheerpreview
- De feedbackknop werkt vanaf de homepage en verdwijnt op de feedbackpagina zelf.
- De algemene **teamenquête** is gekoppeld aan `https://form.jotform.com/263344051394051`.
- Het afzonderlijke **snelle verbeterpuntenformulier** is gekoppeld aan `https://form.jotform.com/263343926010046`.
- De aparte bestuursenquête wordt nergens als openbare paginalink aangeboden.
- Contactformulier: verzendknop blijft uitgeschakeld; geen echte berichten verstuurd.
- De beheerpagina benoemt duidelijk de tijdelijke demonstratiestatus, zonder echte accounts/rechten.
- PR kan een fictief tekstvoorstel indienen; bronhouder kan goedkeuren; PR kan de voorbeeldtekst daarna uitsluitend lokaal in het browservenster demonstratief publiceren.
- Een nieuwe paginalading herstelt de demonstratiestatus; er is geen daadwerkelijke online-publicatie of persistente gegevensopslag.
- Het rol-/beheerscherm en de lokale onderdelen wisselen correct.
- Externe links hebben beschrijvende namen en, waar ze in een nieuw tabblad openen, `rel="noopener noreferrer"`.

## 3. Uitkomst

**Status: functionele browseracceptatieronde geslaagd voor de hierboven beschreven scope.**

Er zijn na het corrigeren van twee verkeerde **testverwachtingen** geen reproduceerbare functionele defecten in de geteste websiteonderdelen vastgesteld. Daarom is **geen wijziging aan de live website nodig of uitgevoerd** in Bouwblok U. Testbevindingen en openstaande acceptatievoorwaarden zijn in dit verslag vastgelegd.

## 4. Open afhankelijkheden en niet geteste zaken

1. **Team- en bestuursfeedback** over uitstraling, volledigheid, praktische begrijpelijkheid en de inhoudelijke juistheid. De projectcoördinator beoordeelt opmerkingen en bepaalt welke een mogelijke verbeteractie worden. Geen automatische distributie aan bestuur.
2. **Formulierbeheer:** bij Jotform moeten de beperking van inzage tot uitsluitend de projectcoördinator en de afgesproken bewaartermijn (maximaal zes maanden na afronding van de evaluatie) nog afzonderlijk geverifieerd/borgd worden. De formulieren zijn niet vanuit de browser ingestuurd.
3. **Productiegang:** echte kampgegevens 2027, statuten/ANBI-inhoud, formele afspraken, foto- en beeldrechten, privacy, informatiebeveiliging, inlogrechten/2FA en overige akkoordmomenten blijven te bevestigen.
4. **Echte apparaten en gebruikers:** iOS Safari, Android, ouder- en vrijwilligersacceptatie; een geautomatiseerde browsertest is geen vervanging.
5. **Aanvullende toegankelijkheids- en prestatiemeting:** handmatige WCAG-beoordeling en officiële Lighthouse-rapportage zijn nog niet afgerond.
6. **Externe diensten:** geen echte Jotform-inzendingen, berichten, betalingen of inschrijvingen getest. Externe historisch bronlinks zijn op tekst-/veiligheidsattributen gecontroleerd, niet allemaal end-to-end op blijvende beschikbaarheid.

## 5. Besluitvoorstel

Nu **geen grote nieuwe ontwerp- of functiewijzigingen** doorvoeren voordat de eerste teamfeedback is geïnventariseerd. Alleen reproduceerbare technische problemen of overeengekomen kleine verbeteringen blijven tussentijds wenselijk. De bestaande officiële BJK-website blijft ongemoeid.
