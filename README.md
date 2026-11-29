# DriveFlow Server voor Home Assistant

Officiële publieke Home Assistant-repository voor **DriveFlow Server** (app, v0.6.13-beta3) en de **DriveFlow-integratie** (Marketplace, v0.6.5).

## Installeren

1. Home Assistant → **Instellingen → Apps → App installeren**.
2. Rechtsboven **⋮ → Repositories**.
3. Voeg `https://github.com/Joost05/DriveFlow-Server` toe.
4. Zoek **DriveFlow Server** en installeer.

De server gebruikt poort **8098** en vereist je bestaande DriveFlow API-token (minimaal 32 tekens). Geoapify is optioneel.

## DriveFlow-integratie (Marketplace)

De integratie toont ritten, kilometers, Discovery en voertuigen als sensoren in Home Assistant. Vereist Home Assistant 2026.3 of nieuwer (logo's).

1. Home Assistant → **Instellingen → Marketplace**.
2. Voeg `https://github.com/Joost05/DriveFlow-Server` toe als eigen repository, categorie **Integratie**.
3. Installeer **DriveFlow** en herstart Home Assistant.
4. Voeg de integratie toe met het adres van je DriveFlow Server en het API-token.

Releases van de integratie heten `integration-vX.Y.Z`. Gebruik in deze repository geen andere (niet-pre-)releases, want de Marketplace neemt de nieuwste release als integratieversie.

## Belangrijk bij een bestaande DriveFlow Server

**Verwijder je huidige DriveFlow Server niet.** Een installatie vanuit een andere repository kan een andere Supervisor-appidentiteit krijgen. Hierdoor worden bestaande private `/data`-gegevens (database, back-ups, tellerstanden, foto’s) **niet automatisch gedeeld**.

Maak eerst een volledige Home Assistant-back-up en een afzonderlijke back-up van je huidige DriveFlow Server. Leg de huidige appidentiteit vast. Migreer de database en bestanden pas nadat het herstelpad is getest, en controleer alle bestaande records voordat je de nieuwe installatie gebruikt.

**Installeer en start niet twee instanties tegelijk op poort 8098.**

Deze openbare repository bevat uitsluitend broncode; geen persoonlijke ritgegevens, API-tokens of historische observatievensters.

## Ontwikkeling

De broncode wordt ook bewaard in de privérepository `Joost05/DriveFlow` (`haos/driveflow_server` en `home_assistant/custom_components/driveflow`). Beide kopieën worden byte-gelijk gehouden; installatie op Home Assistant gaat via deze repository.

Road Discovery 2.1 bevat server-side segmentopslag en incrementele synchronisatie-API. Automatische synchronisatie vanuit Home Assistant en de Android-cache volgen in latere versies.
