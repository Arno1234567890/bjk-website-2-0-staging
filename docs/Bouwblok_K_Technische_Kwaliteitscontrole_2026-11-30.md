# BJK Website 2.0 – Bouwblok K: technische kwaliteitscontrole
Datum: 30 november 2026
Omgeving: `https://bjk.hellemons.tech/` (testprototype, niet de officiële BJK-website)
Geteste code: `3b4f648a8137c0d6f49e905089bb5d5b21afaf74`

## Afbakening en conclusie
Dit is een tussentijdse kwaliteitscontrole van de **statische, publiek toegankelijke testsite**, niet de formele acceptatie van de productieomgeving. Er zijn geen echte aanmeldingen, betalingen, gebruikersaccounts, backend-API's of opslag van persoonsgegevens aangesloten. Een positief resultaat van deze controle is uitdrukkelijk **geen penetratietest** of verklaring dat het toekomstige BJK-platform veilig is.

## Gecontroleerd en in orde
- HTML/JS: JavaScript succesvol syntactisch geparseerd; geen dubbele HTML-ID's, ontbrekende `$('<id>')`-doelen of niet-bestaande `data-route`-pagina's gevonden.
- Alle 13 publieks- en demopaginaroutes in de broncode aanwezig; elk heeft een H1.
- Alle 10 door de site gebruikte WebP-fotobestanden en het Excel-aanleversjabloon bestaan in de bronrepository.
- Alle 16 statische afbeeldingen hebben een `alt`-attribuut, alle 13 onderzochte formuliercontrols zijn gekoppeld aan een label (of hebben ook een ARIA-label).
- Op links met `target="_blank"` is `rel="noopener noreferrer"` aanwezig.
- Testsite bevat `meta name="robots" content="noindex, nofollow"` en blijft duidelijk herkenbaar als prototype.
- Er zijn geen live client-side requests, opslagmodules of echte verzendstromen in de inline JavaScript aangetroffen.
- Functionele browserchecks: kampenfilter en kampvergelijking, detailpagina, aanmeld-demo, ouder-FAQ, organisatiestructuur, ANBI/statutenpagina, historie, EHBO-vrijwilligersroute en contact.
- Specifieke tweede test van het geboortejaarfilter: selectie 2012 toont terecht geen matches; na terugzetten naar 'Alle kampen tonen' verschijnen opnieuw 3 kaartjes (Kamp A, B, C). De eerste bredere test suggereerde ten onrechte een resetfout.
- Nieuwe router met normale browsergeschiedenis: echte browserknoppen Vorige/Volgende werken bij Over BJK ↔ ANBI, met correcte zichtbare H1 en dynamische documenttitel.
- Interne ANBI-sprong naar 'Statuten' en 'Direct naar de inhoud'-springlink zijn in de browser getest.

## Doorgevoerde reparaties
1. Navigeer-acties gebruiken `history.pushState`, gecombineerd met terug/vooruit-afhandeling; het oude `replaceState`-gedrag verhinderde browsergeschiedenis.
2. Bij paginawisseling wordt de H1 toegankelijk focusbaar gemaakt en de documenttitel aan de actuele pagina aangepast.
3. Springlink naar de hoofdinhoud toegevoegd voor toetsenbordgebruik.
4. Metatag voor beschrijving toegevoegd terwijl `noindex` behouden blijft.
5. Scroll-offsets voor interne organisatie-, ANBI- en FAQ-sprongen verbeterd.
6. De beheerpreview heeft nu ook een eigen H1.
7. Mobiele menuknop actualiseert haar toegankelijke omschrijving bij openen/sluiten.

## Onvolledig / nog te verifiëren
- **Echte responsieve test op devices:** De externe browsertest kon geen aantoonbaar vaste viewport van 320, 390 of 768 px instellen. Het resultaat is indicatief, niet voldoende om mobiele weergave definitief goed te keuren. Test op telefoon/tablet en op schermbreedtes 320/375/390/768/1024 px blijft open.
- **WCAG-toegankelijkheid:** Formuliervelden, koppen en navigatie zijn op broncodeniveau gecontroleerd, maar kleurcontrast, toetsenbordvolgorde, screenreaders en alle dynamische statussen nog niet volledig volgens WCAG 2.2 AA.
- **Prestaties:** geen gemeten Lighthouse/Core Web Vitals-scores; de pagina blijft een relatief grote single-page demonstratie. Metingen op mobiel en langzame verbinding moeten nog plaatsvinden.
- **Technische beveiliging:** responseheaders, CSP, sessiebeheer, MFA, auditlogs, backend-controles, uploads, rate limiting, kwetsbaarheidsscans en penetratietest kunnen niet als voltooid worden beschouwd. In het prototype zijn rollen alleen visueel gesimuleerd. **Voor productielivegang geen persoonsgegevens of echte inschrijvingen zonder afzonderlijke security-go/no-go (W-15).**
- **ANBI/Statuten/2027-kampen:** inhoud, juridische teksten, officiële kampgegevens, beeldrechten en besturing vereisen nog formele controle en bronhouder-goedkeuring.

## Aanbevolen volgorde
1. Mobiele/device-test en WCAG-basiscontrole.
2. Lighthouse-prestatiemeting en afbeeldingen/navigatie optimaliseren waar nodig.
3. Verdere inhoudelijke aanvulling per BJK-bronhouder (niet blokkerend voor deze testsite).
4. Vóór productie: backendarchitectuur, autorisatie/MFA, privacyrisicobeoordeling, herstelprocedure en onafhankelijke beveiligingstest; go/no-go bij bestuur.

## Wijzigingsstatus
Broncode: `3b4f648a8137c0d6f49e905089bb5d5b21afaf74`.
Render: deploy van deze commit op 30 november 2026 door service als `live` bevestigd.
Website 1.0: niet gewijzigd.
