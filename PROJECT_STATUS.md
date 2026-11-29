# DriveFlow Server (publieke HAOS-distributie): projectstatus en changelog

> Laatst bijgewerkt: 2026-11-29 (PR: main naar v0.6.13-beta1 voor overstap HAOS van lokale app naar GitHub-app). Dit document is de overdrachtsbron voor volgende chats en agents. Het beschrijft wat aantoonbaar in GitHub staat. Het is **geen bewijs** dat een versie gebouwd, getest of op een Home Assistant-installatie draait.

## 1. Werkafspraken

- **Lees dit bestand eerst** voordat je iets in deze repository wijzigt. Lees daarna de actuele code en de recente commits.
- **Werk dit bestand bij iedere wijziging bij**, bij voorkeur in dezelfde commit of PR. Dat geldt ook als de wijziging nog niet af is. Vermeld datum, branch, commit, versie, gewijzigde bestanden, het doel, de tests met hun resultaat en de vervolgstap.
- **Nooit iets verwijderen, resetten of overschrijven zonder voorafgaande expliciete toestemming van de gebruiker.** Dat geldt voor bestanden, workflows, branches, configuratie en historie. Bestaande gebruikersdata in HAOS `/data` (database, back-ups, tellerstanden, foto's) blijft altijd behouden.
- Introduceer geen nieuwe Supervisor-appidentiteit (`slug`) zonder een goedgekeurd migratieplan.
- Noem niets "geslaagd" of "gepubliceerd" zonder feitelijk bewijs, zoals een run-ID of commit.
- Dit is een **publieke** repository. Zet er nooit API-tokens, persoonsgegevens of ritgegevens in.
- Eerdere changelogregels blijven staan. Nieuwe regels komen bovenaan.

## 2. Basis

| Onderdeel | Waarde (gecontroleerd 2026-11-23) |
| --- | --- |
| Repository | `Joost05/DriveFlow-Server` (publiek), default branch `main` |
| Hoofdbron | Privérepository `Joost05/DriveFlow`, map `haos/driveflow_server`. Projectstatus staat daar in `docs/DRIVEFLOW_STATUS.md` |
| App | `driveflow_server/`, slug `driveflow_server`, poort 8098 |
| Versie in `driveflow_server/config.yaml` | `0.6.11` |
| Versie in `README.md` | `v0.6.3`. **Wijkt af van config.yaml**, nog gelijktrekken |
| Workflows | `catalog-validation.yml`, `discovery-server-tests.yml` |
| Featurebranches | `feature/discovery-place-parity`, `feature/discovery2-national-catalog-alpha1`, `feature/discovery2-reviewed-migration-preview`, `feature/speed-catalog-data-pipeline` |
| Laatste commit `main` | 2026-11-21: `ci: register public NDW catalog branch validations without release` |

## 3. Open punten

| ID | Onderwerp | Status |
| --- | --- | --- |
| DFS-01 | README noemt v0.6.3, `config.yaml` noemt 0.6.11 | Open |
| DFS-02 | Welke versie draait werkelijk op de HAOS-installatie | 2026-11-29: lokale app 0.6.13-beta1 |

## 4. Changelog (nieuwe vermeldingen bovenaan)

### 2026-11-29: v0.6.13-beta1 naar main (PR) voor overstap HAOS lokale app → GitHub-app

- **Aanleiding:** gebruiker wil DriveFlow Server op HAOS vanuit deze GitHub-repository draaien i.p.v. de handmatige lokale app. Op HAOS draait `local_driveflow_server` **0.6.13-beta1**; `main` staat op 0.6.11. Overstappen vanaf main zou een downgrade zijn.
- **Wijziging:** branch `release/v0.6.13-beta1-main` = merge van `feature/discovery2-reviewed-migration-preview` (@ `ff4da32`) in `main`. Merge-basis `88dd1c7`; main-only commits (`AGENTS.md`, `PROJECT_STATUS.md`, NDW-validatieworkflow) blijven behouden. Slug `driveflow_server`, poort 8098, `map: share:ro` ongewijzigd. Wordt pas actief na merge van de PR in `main`.
- **Tests:** lokaal `pytest` in `driveflow_server/`: 93 passed. Branch-CI `ff4da32`: "Package DriveFlow local Home Assistant addon beta" success; "DriveFlow Discovery server verification" success op `c9a61d9`.
- **Verwijderd/vervangen:** geen. HAOS `local_driveflow_server` en zijn `/data` blijven staan.
- **Vervolgstap (akkoord gebruiker 29-11):** na merge HA-back-up; GitHub-app `9590afc0_driveflow_server` installeren; `/data` overzetten via HA-back-up; oude app stoppen (niet verwijderen); controle.
- **DFS-02:** werkelijk draaiende versie vastgesteld: 0.6.13-beta1 (lokale app).

### 2026-11-23: statusbestand aangemaakt

- **Gewijzigde bestanden:** `PROJECT_STATUS.md` (nieuw) en `AGENTS.md` (nieuw, met de werkafspraken).
- **Behoudscontrole:** alleen documentatie toegevoegd. Code, workflows, branches en data zijn ongewijzigd en er is niets verwijderd.
- **Tests/build:** niet nodig, want het gaat alleen om documentatie.
