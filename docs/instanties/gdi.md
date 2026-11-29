# GDI voorbeeld

*Programmeringsraad. Spiegelt de Programmeringsraad GDI, voor de generieke digitale infrastructuur.*

## Rol in het stelsel

GDI voorbeeld staat voor de partij die beslist welk werk aan de generieke digitale infrastructuur wordt gedaan. De echte Programmeringsraad GDI stelt elk jaar het programmeringsplan op en adviseert over de ontwikkeling van de GDI; de staatssecretaris van BZK besluit erover ([instellingsbesluit](https://zoek.officielebekendmakingen.nl/stcrt-2022-18861.pdf)). In de demo keurt GDI voorbeeld het voorstel en het programma MOZa goed. Dat is een bewuste vereenvoudiging: de raad en het besluit van de staatssecretaris zijn hier één stap, omdat de demo laat zien hoe informatie door de keten gaat en niet hoe de raad vergadert. GDI geeft het programma niet zelf op: het legt het opdrachtgeverschap bij het Ministerie van BZK voorbeeld, als gedelegeerd opdrachtgever. GDI wil op het programma kunnen meelezen, waarschijnlijk via BZK; dat is niet gebouwd.

De begroting gaat door de keten: het toegekende bedrag is de begroting van BZK, en de offertes van MOZa en ODI vullen er elk een deel van in. Hoe dat gaat en wat grip daarvan nog mist, staat in [Een begroting in de keten](../domein.md).

## Hoort bij

- **Moeder:** geen moeder in de demo
- **Dochters:** geen

## Koppelingen

**[Ministerie van BZK voorbeeld](bzk.md): opdrachtgever of opdrachtnemer (`counterpart`)**

- GDI is opdrachtgever van Gedelegeerd opdrachtgeverschap MOZa voorbeeld 2026. Het ziet de stand als iemand de opdracht opent.
- De uitputting alleen als iemand erom vraagt en BZK de financiële inzage aanzet. De bootstrap zet die niet.

## Wie werkt er

- Petra Programmering: voorzitter van de Programmeringsraad, keurt het programma goed ([GDI-VZ](../personas/GDI-VZ.md))
- Stef Stelsel: secretaris van de Programmeringsraad, opdrachtgever namens GDI ([GDI-SEC](../personas/GDI-SEC.md))
- Britt Beheer: beheerder van de grip van GDI ([GDI-BEH](../personas/GDI-BEH.md))

## In de voorbeelddata

Dataset `gdi`.

**Mensen**

- Britt Beheer, beheerder.
- Petra Programmering, tekenbevoegde en lezer, voorzitter van de Programmeringsraad GDI voorbeeld.
- Stef Stelsel, aanvrager, secretaris van de Programmeringsraad GDI voorbeeld.
- Gijs Generaal, lezer, secretaris-generaal.

**Mandaat:** het Mandaatbesluit BZK 2025, onderdeel BZK Kerndepartement en ABD, met de secretaris-generaal als hoofd. Gijs Generaal is eigenaar van de organisatie. Petra Programmering heeft de functie directeur, met mandaat uit het besluit, en gaf Stef Stelsel, programmamanager, ondermandaat tot € 50.000. Zie [de voorbeelden](../mandaten.md#de-voorbeelden) in mandaten en RegelRecht.

**Opdracht**

- Gedelegeerd opdrachtgeverschap MOZa voorbeeld 2026, aan het Ministerie van BZK voorbeeld, 1 januari tot en met 31 december 2026. Regels: Programmabudget MOZa voorbeeld 2026 (€ 1.580.000) en Uitvoering via ODI voorbeeld 2026 (€ 300.000). Offerte van 20 oktober 2025, geldig tot en met 30 november 2025. Petra tekende op 10 november 2025. Eigenaar Stef. De opdracht is in uitvoering en gedeeld met de grip van BZK.
- Grip kent geen goedgekeurd programma. Daarom staat de goedkeuring er als iets wat grip wel kent: een opdracht van GDI aan BZK.

**Organisaties:** GDI voorbeeld en het Ministerie van BZK voorbeeld.

## Op de demo-omgeving

- **Draait:** sinds 28 november 2026; open de instantie via de startpagina https://grip-voorbeeld.rijks.app/
- **Uitrol:** `gdi`, in het project `gv-ukr`
- **Peer in FSC:** `g`
- **Adres:** `https://component-1-gdi-<project>.<basisdomein>/`
- **Op de startpagina:** rol "Opdrachtgever", met de zin "Keurt het programma MOZa voorbeeld goed en legt het opdrachtgeverschap bij het Ministerie van BZK voorbeeld."

## Scenario's

- [GDI, BZK en MOZa](../scenarios/gdi-bzk-moza.md)

## Wat grip hier nog niet kan

- **Een goedgekeurd programma.** Grip kent het begrip niet; een opdracht staat ervoor.
- **Meelezen op MOZa.** GDI heeft geen koppeling met MOZa voorbeeld en leest niet mee via BZK.
- **Rapportage en overleg.** De raad ziet geen stand van het programma en heeft geen plek voor zijn besluiten.

## Bronnen

- [Instellingsbesluit Programmeringsraad GDI (Staatscourant 2022, 18861)](https://zoek.officielebekendmakingen.nl/stcrt-2022-18861.pdf): het programmeringsplan, het advies en wie besluit
