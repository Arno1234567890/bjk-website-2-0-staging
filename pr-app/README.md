# BJK PR-projectportaal

Deze map is een **afzonderlijke** applicatie, volledig gescheiden van BJK Website 2.0.

## Omvang
- Login en eenmalige uitnodigingen voor persoonlijke accounts
- Server-side beheerders-/lidrechten; iedere deelnemer ziet en bewerkt alle acties
- Gantt (week/maand/kwartaal/jaar), actieoverzicht, filters en dashboards
- Opmerkingen, afhankelijkheden met cyclustoetsing, mijlpalen, besluiten
- Privébijlagen in PostgreSQL (maximaal 5 MB), achter sessiecontrole
- Wijzigingshistorie, importcontrole, batch-terugrol en JSON-export
- Alle gegevens bewaard in PostgreSQL, niet in de browser

## Belangrijke voorwaarden
- Gegevens uit het **volledige gezamenlijke PR-beleidsplan 2027** zijn niet in dit project aangeleverd. De enige bevestigde werkgroep in de aangeleverde bronnen is Website. Verzin geen overige werkgroepen; importeer deze na controle.
- E-mailcodes zijn nog NIET geïntegreerd: PR-leden ontvangen een eenmalige uitnodigingslink van een beheerder en kiezen daarna een persoonlijk wachtwoord. De beheerder verstuurt de link via een privébericht. Een SMTP-/mailprovider is vereist voor geautomatiseerde e-mailcodes.
- Render Free PostgreSQL verloopt na 30 dagen; dit is een **testomgeving**, niet geschikt voor blijvende operationele PR-data. Voor werkelijke ingebruikname: stabiele betaalde database, beheerde back-ups en restore-test.
- Voor beheerderactivering: bezoek de URL en voer de eenmalige SETUP_SECRET in via de Render-omgeving. De eerste account wordt automatisch portaalbeheerder.
- Niet publiek publiceren zolang de bestuurlijke rollen, privacy- en bewaartermijnen en databronnen niet formeel gevalideerd zijn.

## Installatie
```bash
cd pr-app
pip install -r requirements.txt
DATABASE_URL=postgresql://... SETUP_SECRET=... NODE_ENV=development PUBLIC_HOSTNAME=localhost gunicorn server:app -b 0.0.0.0:3000
```
De database wordt automatisch voorzien van de tabellen in schema.sql. De broncode bevat geen wachtwoorden of databasecredentials.

## Import
De beheerpagina accepteert CSV (UTF-8; komma of puntkomma) en JSON-arrays. Gevraagde kolommen: title, group (exacte werkgroepnaam), owner, start_date (YYYY-MM-DD), end_date, status, priority, progress, source_id. Eerst preview met ontbrekende werkgroepen of dubbelingen, daarna bevestigen. Alle imports krijgen de status **needs_review**. De websiteprojectplanning 2026-27 blijft apart van het PR-beleidsplan.

## Accountbeheer en importveiligheid
- Iedere ingelogde gebruiker kan via **Wachtwoord wijzigen** het eigen wachtwoord aanpassen. Daarna zijn alle bestaande sessies ingetrokken; beheerders verifiëren opnieuw via authenticator.
- Wijzigingen in gebruikersrollen trekken lopende sessies in, zodat een lid niet ongemerkt als beheerder ingelogd blijft.
- Een import wordt bij definitief opslaan opnieuw server-side gecontroleerd op bestaande titels, bron-ID's, herhaalde regels en bestaande werkgroepen; dit voorkomt dubbelingen bij verouderde of aangepaste previews.
- Een import kan niet worden teruggedraaid als andere acties afhankelijk zijn van de geïmporteerde acties.
