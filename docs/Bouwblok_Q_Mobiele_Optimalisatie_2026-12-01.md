# Bouwblok Q — Mobiele optimalisatie en toegankelijkheid (testprototype)
Datum: 1 december 2026  
Omgeving: https://bjk.hellemons.tech/ (testsite, **niet** de officiële BJK-website)  
Codewijziging: `accecc423cb2dd7b4a188cb665708cf5ee2e1cbf`  
Render-deployment: `dep-dc7hitd9el5s73frnrc0` (deploy success volgens service-events)

## Doel en uitgangspunten

De bestaande BJK Website 2.0-testsite mobiel beter bruikbaar maken, zonder ongeaccordeerde kampinhoud, echte aanmeldfunctionaliteit of privacygevoelige gegevensverwerking toe te voegen.

## Nulmeting via geïsoleerde browser

17 bestaande routes gecontroleerd bij 320, 375, 768 en 1024 CSS-pixels, totaal 68 scherm-/routecombinaties. Gemeten zijn de effectieve documentbreedte, zichtbare overflow en de actieve route; daarnaast zijn aanraakvlakken van knoppen en links geïnspecteerd.

- **Feitelijk probleem:** op de agendapagina bij 320px was `scrollWidth=321` terwijl `clientWidth=305`. De kop `Activiteitenagenda & downloads` bevatte een ononderbroken tekstdeel dat buiten de beschikbare breedte viel.
- **Bediening:** meerdere `.bjk-inline-link`-knoppen hadden slechts circa 16px hoogte. Footerlinks waren vergelijkbaar klein.
- **Overlapping:** de vaste Feedback-knop nam op een smal scherm een relatief groot deel van de onderste hoek in beslag.
- **Kampterrein:** twee schematische achtergrondvormen lopen buiten de grafische container, maar deze worden bewust in de terreinillustratie afgeknipt; dit veroorzaakte geen document-overflow.
- De mobiele navigatie had nog geen Escape-om-te-sluiten-gedrag.

## Uitgevoerde correcties

1. Koppen bij schermbreedtes t/m 350px aangepast met kleinere minimale typografie, automatische afbreking en overflow-wrap.
2. Alle `.bjk-inline-link`-knoppen voorzien van minimaal 44px hoogte; links in de voettekst hebben minimaal 42px hoogte.
3. De mobiele Feedback-knop compacter gemaakt, met zichtbaar tekstlabel, touch target en respect voor de onderste safe-area. De knop is verborgen op de feedbackpagina zelf.
4. Mobiel menu sluit bij Escape, klik buiten het menu en overgang naar een brede weergave; Escape herstelt de toetsenbordfocus op de menuknop.
5. Geen wijzigingen in externe enquêtes, echte inschrijvingen, bankgegevens, rollen of officiële BJK-website.

## Hercontrole op gepubliceerde testsite

- **68 van 68** route-/viewportcombinaties zijn geladen; alle hadden `scrollWidth <= clientWidth + 3` (in praktijk geen gemelde overflow).
- Geen gedetecteerde tekstknoppen van de klasse `.bjk-inline-link` onder 40px hoog.
- Geen gedetecteerde footerlinks onder 40px hoog.
- Feedback-route bevat het nieuwe ontwerp en de compacte Feedback-knop wordt correct alleen op de andere routes getoond.
- Mobiel menu: openen resulteert in `aria-expanded=true`; Escape sluit (`false`) en focus gaat terug naar `mobilemenu`; klik buiten het menu sluit eveneens.
- Geen ongehandelde browser-`pageerror`-gebeurtenissen tijdens deze controles.

## Niet afgedekt / vervolg

Deze test is **geen volledige WCAG 2.2-audit** en geen formele acceptatie door ouders, vrijwilligers of bestuur. Nog aanvullend te beoordelen:
- Echte fysieke toestellen (iOS Safari, Android Chrome) en verschillende lettergrootten/200% zoom.
- Toetsenbordnavigatie over alle individuele interacties, screenreaders (VoiceOver/TalkBack), focusvolgorde en meldingen bij dynamische inhoud.
- Contrast, tekstafstand, Lighthouse/Core Web Vitals en beeldoptimalisatie.
- Inhoudelijke juistheid, formulierbeheer en privacyinstellingen blijven aparte trajecten.
- Alle 2027-kampgegevens en statusindicaties zijn fictief; er zijn geen werkende officiële inschrijvingen of betalingen.

**Besluit:** Bouwblok Q mobiel-technisch verbeterd en getoetst op de 17 routes. Verdere formele toegankelijkheidstests en teamfeedback blijven open.
