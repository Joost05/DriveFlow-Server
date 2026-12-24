# DriveFlow Server (publieke HAOS-distributie): projectstatus en changelog

> Laatst bijgewerkt: 2026-12-24 (integratie 0.6.18: één rijscore 1–10, server 0.6.13-beta16). Dit document is de overdrachtsbron voor volgende chats en agents. Het beschrijft wat aantoonbaar in GitHub staat. Het is **geen bewijs** dat een versie gebouwd, getest of op een Home Assistant-installatie draait.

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
| DFS-02 | Welke versie draait werkelijk op de HAOS-installatie | 2026-12-24: app 0.6.13-beta16 (via GitHub-repo) |

## 4. Changelog (nieuwe vermeldingen bovenaan)

### 2026-12-24: integratie 0.6.18 — één rijscore
- **Vraag gebruiker (18:07):** één score i.p.v. de oude rijscore /100 naast de zuinigheidsscore /10; herkenning zoals de Samsung-rithistorie.
- **Integratie 0.6.18:** weergavenamen "Rijscore laatste rit", "Rijscore week", "Rijscore maand" (icoon `mdi:steering`); entity-ID's blijven `sensor.driveflow_<voertuig>_zuinigheidsscore_laatste_rit` / `_week` / `_maand`. Nieuw attribuut `scherpe_bochten`. Server ongewijzigd (0.6.13-beta16; `eco_json` bevat nu ook `turns` en `v`).
- **Tests:** `python3 -m pytest -q`: 155 passed.
- **HAOS (door Claude, 2026-12-24 20:52):** `update.install` versie `4acbb84` zonder fout; HA nog niet herstart sinds 18:04, dus 0.6.17/0.6.18 laden pas na herstart door gebruiker.

### 2026-12-24: server 0.6.13-beta16 + integratie 0.6.17 — DF-09 zuinigheidsscore, DF-10 OBD-verbruik
- **Vraag gebruiker (17:12):** DF-09 en DF-10 maken. DF-10: nog geen adapter; alleen voor de SEAT Leon (gewone ELM327 Bluetooth).
- **Server (additief):** `sync_trips` kolommen `eco_score`, `eco_json` (DF-09) en `obd_liters`, `obd_source` (DF-10). Ritsync accepteert optioneel `eco` (object, `score` 1–10, max. 2000 tekens JSON) en `obd` (`liters` 0–500, `source` `fuel_rate`/`maf`); een ritsync zonder deze velden laat opgeslagen waarden staan. Samenvatting per voertuig: `eco_last_score`, `eco_last`, `eco_last_at`, `eco_week_avg`/`eco_month_avg` (afstandsgewogen) met aantallen; `obd_last_liters`, `obd_last_l_100km` (rit ≥ 1 km), `obd_last_source`, `obd_last_at`, `obd_month_liters`, `obd_month_l_100km`.
- **Integratie 0.6.17:** vaste entity-ID's `sensor.driveflow_<voertuig>_zuinigheidsscore_laatste_rit`, `_zuinigheidsscore_week`, `_zuinigheidsscore_maand` (attributen: aftrek per onderdeel, hard optrekken/remmen, aandeel te snel/stationair, gelijkmatigheid, ritten week/maand) en `_verbruik_laatste_rit_obd` (eenheid volgt app-voorkeur), `_liters_laatste_rit_obd`, `_liters_deze_maand_obd` (unknown zonder adapter).
- **Tests:** `EcoSummaryTest`, `ObdSummaryTest`, uitbreiding `test_integration_range.py`; `python3 -m pytest -q`: 155 passed. App beta71 (privérepo) levert de gegevens (Play intern run 51629131908 success).
- **HAOS (door Claude, 2026-12-24 18:04):** app 0.6.13-beta16 gestart (log "ready on port 8098"); integratie `7a0f7d6` (0.6.17) gedownload, herstart door gebruiker nodig.

### 2026-12-23: server 0.6.13-beta15 — thuiszone voor de wekelijkse kilometerstandvraag
- **Vraag gebruiker (17:23/17:24):** de app moet vaker om de kilometerstand vragen (alle voertuigen, één keer per week), alleen als hij echt thuis is volgens de HA-zone, zodat de HA-automatisering die dagelijks vraagt weg kan.
- **Nieuw:** `ha_zone.py` leest `zone.home` via de Supervisor-API (`http://supervisor/core/api/states/zone.home`, `SUPERVISOR_TOKEN`), 10 min cache, laatst bekende zone bij een fout; endpoint `GET /v1/home-zone` (met token) → `latitude`, `longitude`, `radius_m`, of 404.
- **`config.yaml`:** `homeassistant_api: true` (nieuwe add-on-toestemming: alleen lezen van de thuiszone). Dockerfile kopieert `ha_zone.py`.
- **Tests:** `test_ha_zone.py`; `python3 -m pytest -q`: 149 passed. App beta70 (privérepo) gebruikt dit (Play intern run 51382450861 success).
- **HAOS (door Claude, 2026-12-23 17:40):** app bijgewerkt naar 0.6.13-beta15 en gestart, `homeassistant_api` true; `curl -H "Authorization: Bearer …" http://192.168.1.173:8098/v1/home-zone` → HTTP 200 met `zone.home` (straal 200 m).

### 2026-12-23: server 0.6.13-beta14 + integratie 0.6.16 — DF-08 verbruik per tankbeurt, DF-11 geschatte tellerstand
- **Vraag gebruiker (n.a.v. DriveFlow PR #23, DF-08/DF-11):** verbruik per tankbeurt (vol-tot-vol) met historie naar HA; kilometerstand bij elke tankbeurt als bevestigde stand, overslaan = schatting gemarkeerd.
- **Fout hersteld:** `fuel_last_consumption_l_100km` was "liters laatste tankbeurt / km sinds vorige tankbeurt" en dus fout na een deeltanking (mogelijk sinds app beta68). Nu het laatste vol-tot-vol-interval (liters van alle tankbeurten na de vorige volle t/m deze volle).
- **Server:** `fuel_range.intervals` en `fuel_range.consumption`; nieuwe velden `fuel_avg_l_100km` (laatste ≤5 intervallen), `fuel_consumption_trend` (`zuiniger` / `gelijk` / `minder zuinig`, ±3 % t.o.v. de ≤5 vorige intervallen), `fuel_consumption_history` (≤10, nieuwste eerst: datum, km, liters, l_100km, geschat), `fuel_last_interval_km`, `fuel_last_interval_liters`, `fuel_last_interval_estimated`. Detailsync accepteert optioneel `odometer_estimated` (bool) bij tankbeurten.
- **Integratie 0.6.16:** nieuwe sensor `sensor.driveflow_<voertuig>_gemiddeld_brandstofverbruik` (eenheid volgt app-voorkeur, vaste entity-ID); "Werkelijk brandstofverbruik" krijgt attributen `trend`, `laatste_tankbeurt`, `km_tussen_volle_tankbeurten`, `liters_tussen_volle_tankbeurten`, `kilometerstand_geschat`, `geschiedenis` (met `verbruik` in de voorkeurseenheid). Bestaande entity-ID's ongewijzigd.
- **Tests:** `ConsumptionTest` in `test_fuel_range.py`, uitbreiding `test_integration_range.py`; `python3 -m pytest -q`: 144 passed.
- **HAOS (door Claude, 2026-12-23 17:17):** app 0.6.13-beta14 gestart (log "ready on port 8098"); integratie `c04fa62` (0.6.16) al door Marketplace gedownload, herstart door gebruiker nodig. Live ritvoortgang geverifieerd: VW Caddy `huidige_ritafstand` 24,83 km tijdens rit, `huidige_plaats` Heerde-Kern (`huidige_weg` unknown); actieradius Caddy 606 km, Leon 446 km.

### 2026-12-21: server 0.6.13-beta13 + integratie 0.6.15 — actieradius, tankinhoud, live ritvoortgang
- **Vraag gebruiker:** per voertuig "Geschatte actieradius" (km) en "Geschatte tankinhoud" (% en liters) met attributen waarop de schatting rust; unknown (niet 0) zonder volle tankbeurt of tankinhoud; tijdens de rit elke km of 60 s updates (GPS-kilometerstand, km vandaag, rijtijd vandaag, huidige weg/plaats, actieradius); bestaande entity-ID's ongewijzigd.
- **Server (nieuw):** `fuel_range.py` (km/L = gemiddelde van de laatste ≤5 vol-tot-vol-intervallen ≥ 50 km, anders het ingestelde verbruik; liters over = tankinhoud − km sinds laatste volle tankbeurt / km/L + latere deeltankingen, begrensd 0..tank), `live_trip.py` (tabel `live_trips`, één rij per voertuig, vervalt na 15 min of zodra de rit als afgerond is gesynchroniseerd), endpoint `POST /v1/live/trip` (`driveflow-live-trip-v1`, max. 4 KB, `ended:true` wist de rij).
- **Server (gewijzigd, additief):** `sync_vehicle_meta.tank_capacity_l` (ALTER, 1–500 L); detailsync tankbeurten accepteert optioneel `full` (bool; ontbreekt = vol, zoals het verbruik al aannam); `detail_store.summary` telt een lopende rit mee in km/rijtijd vandaag/week/maand/totaal van voertuig en totaal (niet in categorieën of ritaantallen) en in de GPS-kilometerstand, en levert `range_km`, `fuel_level_pct`, `fuel_level_l`, `range_fill_at`, `range_km_since_fill`, `range_km_per_l`, `range_consumption_source`, `tank_capacity_l`, `live_trip_active`, `live_trip_km`, `live_trip_minutes`, `live_road`, `live_place`, `live_updated_at`. Dockerfile kopieert `fuel_range.py` en `live_trip.py`.
- **Integratie 0.6.15:** nieuwe voertuigsensoren met vaste entity-ID `sensor.driveflow_<voertuig>_…`: `geschatte_actieradius` (km), `geschatte_tankinhoud` (%), `geschatte_tankinhoud_liters` (L), `huidige_ritafstand` (km), `huidige_weg`, `huidige_plaats`. Attributen: `laatste_volle_tankbeurt`, `km_sinds_tanken`, `verbruik_km_per_liter`, `verbruik_bron`, `tankinhoud_l`, `rit_bezig`. Bestaande unique ID's/entity-ID's ongewijzigd. Coordinator blijft elke 60 s pollen.
- **Tests:** `test_fuel_range.py` (berekening, unknown i.p.v. 0, live rit in summary, verlopen/afgeronde live rit, validatie), `test_integration_range.py`; `test_in_place_upgrade.py` naar beta13. `python3 -m pytest -q`: 138 passed.
- **App:** DriveFlow beta68 (privérepo) stuurt tankinhoud, `full` en de live ritvoortgang; naar Play interne test-track (run 50877156566 success).
- **HAOS (door Claude, 2026-12-21 20:20):** app bijgewerkt naar 0.6.13-beta13 en gestart; log "DriveFlow Server 0.6.13-beta13 ready on port 8098", provincie-index gereed. Integratie: Marketplace toonde geen update (`update.driveflow` bleef op `e3abda1`, ook na `update_entity`); door Claude geïnstalleerd met `update.install` versie `b58af13` (0.6.15), Marketplace-reparatie "restart_required" aangemaakt 20:23. HA-herstart door gebruiker nodig.

### 2026-12-21: integratie 0.6.14 — verbruik in de eenheid uit de app
- **Vraag gebruiker:** sensor "Werkelijk brandstofverbruik" kwam altijd in L/100 km binnen, terwijl "Voorkeur verbruikseenheid" op `kml` staat.
- **Nieuw:** `custom_components/driveflow/consumption.py` (`unit_for`, `convert`; zonder HA-imports).
- **`sensor.py`:** voor `fuel_last_consumption_l_100km` volgen waarde en `native_unit_of_measurement` de voorkeur `fuel_unit` van het voertuig: `kml` → km/L (100 / L/100 km, 2 decimalen), anders L/100 km. Wordt bij elke coordinator-update opnieuw bepaald, dus een wijziging in de app komt vanzelf door. Attributen `voorkeur_eenheid`, `liter_per_100km`, `km_per_liter`. Unique ID en entity-ID ongewijzigd; server ongewijzigd (blijft L/100 km sturen).
- **Gevolg in HA:** bij een eenheidswissel meldt de recorder dat de statistiekeenheid is veranderd (reparatie onder Ontwikkelaarshulpmiddelen → Statistieken); oude waarden blijven in de oude eenheid.
- **Test:** `driveflow_server/test_integration_consumption.py`; `python3 -m pytest -q` in `driveflow_server`: 125 passed.
- **Manifest:** 0.6.14. Nog niet in HA geïnstalleerd/geverifieerd.
- **Correctie:** in `33fd2f0` zijn per ongeluk `__pycache__`-bestanden meegecommit; in `e962e8d` weer uit Git gehaald (alleen niet meer gevolgd) en `.gitignore` toegevoegd (`__pycache__/`, `*.pyc`, `.pytest_cache/`).

### 2026-12-06: eigen logo's voor server-app en integratie (server 0.6.13-beta12, integratie 0.6.13)

- **Vraag gebruiker:** server-app en integratie verschijnen allebei als "DriveFlow" met hetzelfde logo in de HA-updatelijst; graag een eigen logo per onderdeel.
- **Nieuw:** zelfde DriveFlow-grafieklijn, maar server = blauw met server-badge, integratie = paars met koppeling-badge (de Android-app blijft groen). Wordmarks "DriveFlow Server · Home Assistant-app" en "DriveFlow · Home Assistant-integratie", licht en donker.
- **Bestanden:** `driveflow_server/icon.png`, `logo.png`; `custom_components/driveflow/brand/*` en `branding/integration/*` (vervangen op verzoek gebruiker); nieuw `branding/server/*` en generator `branding/source/make_logos_v2.py`. Oude SVG-bronnen in `branding/source` blijven staan. Versies opgehoogd zodat HA de nieuwe logo's ophaalt.
- **Tests:** pytest 121 passed.
- **HAOS (door Claude):** app 0.6.13-beta12 geïnstalleerd en gestart (provincie-index gereed); integratie via Marketplace naar `7c60e89` gedownload, HA-herstart door gebruiker nodig.

### 2026-12-06: server 0.6.13-beta11 — herstel opstartfout beta10

- **Melding gebruiker:** DriveFlow Server in fout, niet bereikbaar vanaf de telefoon.
- **Oorzaak (log op HAOS):** `ModuleNotFoundError: No module named 'discovery_live'`. De `Dockerfile` kopieert een vaste lijst modules; `discovery_live.py` (nieuw in beta10) stond er niet in. Tests draaiden buiten de image en zagen dit niet.
- **Fix:** `discovery_live.py` toegevoegd aan `COPY`; nieuwe test `test_dockerfile_modules.py` controleert dat elke lokale module die `server.py` (direct of indirect) importeert in de image wordt gekopieerd. Versie 0.6.13-beta11. Geen data gewijzigd.
- **Tests:** pytest 121 passed.
- **HAOS (door Claude):** geüpdatet naar 0.6.13-beta11 en handmatig gestart (stond nog in fout); draait, provincie-index gereed, HA-integratie haalt weer data op.

### 2026-12-06: server 0.6.13-beta10 + integratie 0.6.12 — live Road Discovery-status

- **Doel:** laatste openstaande punt van de Road Discovery → DriveFlow-checklist: HA-sensoren voor huidige weg, huidige plaats, prestaties, dagdoelen en laatste ontdekking (app beta55, tab "Ontdekken").
- **Server:** nieuw `discovery_live.py` (tabel `discovery_live`, één rij met de nieuwste status), endpoint `POST /v1/discovery/live` (auth + `X-DriveFlow-Device-Id`, JSON max. 16 KB, formaat `driveflow-discovery-live-v1`, gevalideerd). `/v1/discovery/statistics` geeft de velden als `live_*` mee. Geen bestaande data gewijzigd.
- **Integratie 0.6.12:** 10 sensoren op het DriveFlow Server-apparaat: Huidige weg, Huidige plaats, Discovery-prestaties behaald (attribuut totaal), Laatste prestatie, Dagdoelen behaald vandaag en Dagdoelenreeks (attributen datum, totaal, doelen), Laatste ontdekking (+ tijdstip), Ontdekte knooppunten, Ontdekte hoogtepunten. Bestaande unique_id's ongewijzigd.
- **Bestanden:** `driveflow_server/discovery_live.py`, `test_discovery_live.py` (nieuw), `server.py`; versie in `config.yaml`, `Dockerfile`, `server.py`, `test_in_place_upgrade.py`; `custom_components/driveflow/sensor.py`, `manifest.json`.
- **Tests:** pytest 120 passed.
- **HAOS (2026-12-06, door Claude):** app 0.6.13-beta10 geïnstalleerd en gestart; integratie via Marketplace naar commit `7111abc` (0.6.12) gedownload.
- **Vervolg:** HA herstarten (gebruiker); sensoren vullen zodra app beta55 (Play run 47658746296) de eerste status stuurt.

### 2026-12-06: integratie 0.6.11 — tikfout sensornaam "GPS kmtand"

- **Melding gebruiker:** na de HA-herstart kwam de nieuwe sensor binnen als "GPS kmtand" (`sensor.voertuigen_driveflow_seat_leon_gps_kmtand`). Gebruiker heeft de 5 entities zelf in HA hernoemd naar "GPS kilometerstand" met entity-id's als `sensor.driveflow_seat_leon_gps_kilometerstand`; die registry-namen blijven bij updates staan.
- **Oorzaak:** de korte weergavenaam vervangt tekstdelen met `str.replace`; "GPS kilometers" → "GPS km" raakte ook "GPS kilometer**s**tand".
- **Fix:** vervanging alleen op hele woorden (`re.sub` met `\b`). Gecontroleerd op alle 134 labels: alleen "GPS kilometerstand" wijzigt; unique_id's ongewijzigd.
- **Bestanden:** `custom_components/driveflow/sensor.py`, `manifest.json` (0.6.11). Server ongewijzigd (0.6.13-beta9 draait op HAOS).
- **Eerdere regel:** de verwachte entity-id `sensor.driveflow_seat_leon_gps_kilometerstand` klopte niet bij installatie; HA maakte `sensor.voertuigen_driveflow_<key>_gps_kmtand` (gebruiker heeft hernoemd).
- **Vervolg:** integratie bijwerken in HA (niet nodig voor de door de gebruiker hernoemde entities).

### 2026-12-06: server 0.6.13-beta9 + integratie 0.6.10 — GPS kilometerstand en verschil GPS

- **Vraag gebruiker:** per voertuig een sensor met de GPS-kilometerstand (laatst bevestigde tellerstand + GPS-km sindsdien); bij de SEAT Leon stond "Smart Odometer verschil GPS" op unknown.
- **Oorzaak unknown** (gecontroleerd via `/v1/odometer` op HAOS): de bevestiging van de SEAT Leon (125259 km, 1-11-2026, camera) heeft `difference_km` −0,027. `detail_store.summary` maakte elk verschil van 1 km of minder `None`. Nu wordt het opgeslagen verschil altijd doorgegeven, afgerond op 0,1 km (Leon: 0,0; Caddy: 3,0). Alleen zonder GPS-schatting in de app blijft het unknown.
- **Nieuw:** `detail_store.summary` geeft per voertuig `gps_odometer_km` = basis + GPS-km van ritten (geen handmatige, niet verwijderd) die op of na het bevestigingsmoment begonnen. Basis = nieuwste van Smart Odometer-bevestiging en bevestigde voertuigstand (`sync_vehicles`). Extra velden `gps_odometer_base_km`, `gps_odometer_base_at`, `gps_odometer_since_km`.
- **Integratie 0.6.10:** sensor "GPS kilometerstand" per voertuig (unique_id `driveflow_vehicles_<key>_gps_odometer_km`, device_class distance, km, state_class total_increasing) met attributen `basisstand_km`, `bevestigd_op`, `gps_km_sinds_bevestiging`. Bestaande unique_id's en entity-id's ongewijzigd.
- **Bestanden:** `driveflow_server/detail_store.py`, `test_gps_odometer.py` (nieuw), versie in `config.yaml`, `Dockerfile`, `server.py`, `test_in_place_upgrade.py`; `custom_components/driveflow/sensor.py`, `manifest.json`.
- **Tests:** `pytest` in `driveflow_server`: 116 passed.
- **Let op:** bij een nieuwe bevestiging die lager uitvalt dan de GPS-stand daalt de sensor; HA ziet dat bij total_increasing als een nieuwe meterstart.
- **HAOS (2026-12-06, door Claude):** app geüpdatet naar 0.6.13-beta9 en draait; `/v1/ha/summary` geeft SEAT Leon `gps_odometer_km` 125619,172 en VW Caddy 111826,962; "verschil GPS" in HA nu 0,0 (Leon) en 3,0 (Caddy). Integratie via Marketplace naar commit `52616d4` gedownload.
- **Vervolg:** HA herstarten (door gebruiker) zodat integratie 0.6.10 laadt; daarna entity `sensor.driveflow_seat_leon_gps_kilometerstand` controleren.

### 2026-12-06: integratie 0.6.9 — parkeerlocaties op de HA-kaart

- **Aanleiding (gemeld door gebruiker):** voertuigen niet zichtbaar op de standaard HA-kaart (`/map`, strategy `map`). Vastgesteld: alle `device_tracker.*_laatst_geparkeerd` hebben `entity_category: diagnostic` (HA-standaard voor TrackerEntity); de kaartstrategie slaat die over.
- **Fix `device_tracker.py`:** `_attr_entity_category=None`. `manifest.json` 0.6.9. Unique IDs ongewijzigd. **Verwijderd/vervangen:** niets.
- **HAOS (11:20):** via Marketplace gedownload `caac9ff` → `8a22eaf`. **11:19–11:27:** na akkoord gebruiker `check_config` valid en HA herstart. Resultaat: trackers `entity_category` null; HA-kaart (`/map`, tab Apparaten) toont Grote bus (Afweg/Ommen), SEAT Leon (Thuis) en VW Caddy (Thuis). Kaartstrategie toont initialen (DSL/DVC/DGb), geen iconen.
- **Tests:** `py_compile` ok.

### 2026-12-06: integratie 0.6.8 — icoon parkeerlocatie

- **Aanleiding (screenshot gebruiker):** HA-kaartkaart toonde "DVC"/"DSL" (initialen van "DriveFlow VW Caddy Laatst geparkeerd") omdat de tracker geen icoon had.
- **Fix `device_tracker.py`:** standaardicoon `mdi:car`. `manifest.json` 0.6.8. Unique IDs ongewijzigd.
- **HAOS (11:10, door Claude):** nog **niet** bijgewerkt naar 0.6.8. Wel per tracker een icoon in de entity registry gezet (Caddy `mdi:van-utility`, Leon `mdi:car-hatchback`, Grote bus `mdi:bus-side`, ID. 7 `mdi:car-electric`) en in het Bubble-dashboard de kaarten op `label_mode: icon`. Gecontroleerd: Leon-kaart toont auto-icoon.
- **Tests:** `py_compile` ok. **Verwijderd/vervangen:** niets.

### 2026-12-06: integratie 0.6.7 — weergave sensoren

- **Aanleiding (gezien bij bouwen Bubble-dashboard, HA 2026-12-06):** kilometerstand toonde "108.728,00 km", percentages "9,5525%", afstanden "357,127 km"; voertuig- en provinciesensoren hadden dubbele namen ("DriveFlow VW Caddy VW Caddy · GPS km deze maand"); leeg kenteken gaf een lege state.
- **Fix `custom_components/driveflow/sensor.py`:** `suggested_display_precision` per type (km 1, kilometerstand/onderhoud-km 0, minuten 0, % 1, EUR 2, EUR/L en EUR/km 3, km/h en m 0, L en L/100 km 1). Voertuigen en provincies krijgen geen extra scope meer in de entiteitnaam (HA zet de apparaatnaam er al voor); totalen en categorieën (gedeeld serverapparaat) behouden hun scope. Lege tekstwaarde → `None` (onbekend). `manifest.json` 0.6.7.
- **Niet gewijzigd:** unique IDs en bestaande entity-ID's (registry) blijven gelijk; states blijven ongewijzigd (alleen weergave). Geen data verwijderd.
- **Tests:** rooktest met gestubde HA-modules (naam, precisie, lege kenteken) geslaagd; geen HA-integratietest gedraaid. Integratie nog **niet** op HAOS bijgewerkt.
- **Bekend, niet opgelost:** (1) categorie-sensoren hebben historische entity-ID's `sensor.driveflow_server_*_2/_3/_4` (Privé/Zakelijk/Onbekend); hernoemen vraagt registry-aanpassing en toestemming gebruiker. (2) Laatste vertrek-/aankomstadres altijd onbekend: `sync_trips` bevat geen adressen/coördinaten, alleen ZIP-snapshots; vereist uitbreiding syncformaat in app + server. (3) Bronkopie in `Joost05/DriveFlow` (`home_assistant/custom_components/driveflow`) nog gelijktrekken.
- **HAOS (10:28–10:36):** door Claude via Marketplace bijgewerkt `d28f896` → `caac9ff` (0.6.7), `core/check_config` valid, HA herstart. Resultaat: config-entry `loaded`, 560 entiteiten, 0 unavailable. Gecontroleerd: kilometerstand "108.728 km", km maand "357,1 km", wegen "9,6%", leeg kenteken "Onbekend", literprijs "2,149 EUR/L", naam "DriveFlow VW Caddy GPS km deze maand" (niet meer dubbel).
- **Vervolgstap:** bronkopie in `Joost05/DriveFlow` gelijktrekken; adressen in syncformaat (app + server) als de gebruiker dat wil.

### 2026-11-29: server 0.6.13-beta8 — verwijderde ritten

- **Melding gebruiker:** na verwijderen van een rit (handmatig of automatisch korte rit) bleef de pauzetijd staan. Vastgesteld in HA: `sensor.driveflow_server_totaal_pauzetijd_*` = 11,117 min sinds 14:47. Oorzaak: de server kende geen verwijderen; eenmaal gesynchroniseerde ritten bleven meetellen (km, rijtijd, pauze).
- **Fix (niet-destructief):** nieuwe tabel `sync_deleted_trips` (id, device_id, deleted_at). Syncformaat `driveflow-trip-sync-v1` krijgt optioneel `deleted_trip_ids` (max 5000). Rijen in `sync_trips`/`snapshot_trips` blijven bestaan, maar alle samenvattingen (`sync_store.summary`, `detail_store` beide queries) en het ritaantal in `/v1/sync/status` sluiten deze ids uit. Herstel = id uit `sync_deleted_trips` halen. Antwoord bevat `deleted`.
- **Tests:** `test_deleted_trips.py` (3); `pytest` 111 passed. Versie 0.6.13-beta8. **Verwijderd/vervangen:** geen data.
- `/v1/ha/trips` toont per rit ook `pause_ms` (om een al eerder verwijderde rit terug te vinden).
- **HAOS (16:20):** door Claude bijgewerkt beta7 → beta8 (met back-up vooraf). `/v1/ha/trips`: enige rit met pauze is `647bb5c6-…` (29-11 13:51–14:23, 18,5 km, 11,1 min pauze, Privé). Nog **niet** als verwijderd gemarkeerd: wacht op bevestiging gebruiker dat dit de verwijderde rit is.

### 2026-11-29: server 0.6.13-beta7 — pauzecontrole betrouwbaar zonder Overpass

- **Meting op HAOS (beta6, 15:42, `curl` naar `/v1/pause/check`):** 3 testpunten: 2× HTTP 503 `NETWORK` na ~36,7 s (alle drie Overpass-servers time-out, Geoapify vond geen auto-parkeerplaats ≤ 90 m → fout), 1× HTTP 200 via Overpass na 14,8 s (`off_road`). Conclusie: publieke Overpass vanaf HAOS onbetrouwbaar; terugval mocht niet eindigen in een fout.
- **Fix `pause_check.py`:** Overpass-timeout 8 s per server; na volledige uitval 10 min overslaan. Terugval Geoapify: auto-parkeerplaats ≤ 120 m (middelpunt grote terreinen) = pauze; anders afstand tot dichtstbijzijnde straat via Geoapify reverse geocoding (`type=street`): ≥ 25 m of geen straat = pauze (`off_road`), < 25 m = geen pauze (`on_road`). Fout alleen als ook Geoapify faalt.
- **Tests:** 3 nieuwe; `pytest` 108 passed. Versie 0.6.13-beta7. **Verwijderd/vervangen:** niets.
- **HAOS (15:55–16:00):** door Claude bijgewerkt beta6 → beta7 (met back-up vooraf). Meting `/v1/pause/check` vanaf HAOS, 4 punten: alle HTTP 200. 1e na 25,4 s (Overpass 3× time-out, daarna Geoapify), daarna < 1 s (Overpass overgeslagen). Uitkomsten: Heerde centrum `on_road` (13,4 m van straat); twee bospunten `off_road` (188 m / 172 m); bij Stationsstraat `parking` (middelpunt 101 m). **Aandachtspunt:** terugval met 120 m-marge kan stilstand vlak bij een parkeerterrein onterecht als pauze tellen.

### 2026-11-29: server 0.6.13-beta6 — pauzecontrole robuuster

- **Aanleiding (gemeld door gebruiker, screenshot app-diagnose 14:51–14:54):** met beta5 gaf elke pauzecontrole "Parkeercontrole mislukt · IllegalStateException" = niet-2xx antwoord van `/v1/pause/check`. Vermoedelijk Overpass (overpass-api.de) niet bereikbaar/geweigerd vanaf HAOS; exacte HTTP-code niet gelogd in de app.
- **Fix `pause_check.py`:** drie Overpass-instanties na elkaar (overpass-api.de, overpass.kumi.systems, overpass.private.coffee), timeout 12 s elk, expliciete User-Agent/Content-Type; antwoordvalidatie. Als alle Overpass-bronnen falen: terugval op Geoapify `parking.cars` (parkeerplaats ≤ 90 m = pauze). Pas als ook dat faalt een fout (app probeert elke minuut opnieuw). Veld `source` (overpass/geoapify) in het antwoord. `server.py` geeft de Geoapify-sleutel door.
- **Tests:** 2 nieuwe terugvaltests; `pytest` 105 passed. Versie 0.6.13-beta6. **Verwijderd/vervangen:** niets.

### 2026-11-29: server 0.6.13-beta5 — pauzecontrole

- **Op verzoek gebruiker:** parkeervakken langs de weg tellen als pauze; ook stilstand ≥ 25 m van een openbare weg; fiets-/motorstallingen niet.
- **Nieuw:** `pause_check.py` + endpoint `GET /v1/pause/check?lat&lon` (met token). Eén Overpass-query: `amenity=parking` (incl. street_side; `access=private/no` uitgesloten) en openbare wegen binnen 30 m (`out geom`). Pauze als binnen een parkeervlak / ≤ 20 m van de rand, parkeerpunt ≤ 60 m, of geen openbare weg binnen 25 m. Stilstand vlak naast de weg (berm/vluchtstrook) bewust géén pauze (GPS kan dat niet van file onderscheiden). Cache per ~10 m-cel 10 min, alleen in geheugen; minimaal 2 s tussen verzoeken. Toegevoegd aan `Dockerfile` COPY.
- **Gewijzigd:** `parking_geoapify.py` categorie `parking` → `parking.cars` (geen fiets-/motorstallingen in de Android Auto-parkeerlijst). Versie 0.6.13-beta5.
- **Tests:** nieuw `test_pause_check.py` (6); totaal `pytest` 103 passed. **Verwijderd/vervangen:** niets.
- **2026-11-29 14:38, gemeld door gebruiker:** HAOS-app bijgewerkt naar 0.6.13-beta5 (niet zelf gecontroleerd; Chrome/laptop niet bereikbaar). Aanleiding: stop op parkeerplaats langs snelweg werd met beta4 niet als pauze gezien (vermoedelijk middelpunt groot parkeerterrein > 90 m).

### 2026-11-29: server 0.6.13-beta4 en integratie 0.6.6 — pauzetijd

- **Doel:** parkeerpauzes uit de app (beta44+) ook op de server en in Home Assistant.
- **Server:** `sync_store.py` — additieve kolom `sync_trips.pause_ms` (ALTER TABLE bij start, standaard 0; bestaande ritten blijven); optioneel veld `pause_ms` in `driveflow-trip-sync-v1` (int, 0..ritduur); oudere apps zonder veld laten opgeslagen waarde staan. `detail_store.py` — rijtijd (`minutes_*`, `last_trip_minutes`) is ritduur min pauze; nieuw `pause_minutes_today/week/month/total` en `last_trip_pause_minutes`. Nieuwe test `test_trip_pauses.py`. Versie 0.6.13-beta4.
- **Integratie 0.6.6:** sensoren Pauzetijd vandaag/week/maand/totaal (totaal en per voertuig) en Laatste rit pauzetijd. Bestaande sensoren ongewijzigd.
- **Gedragswijziging:** rijtijdsensoren tellen pauzes niet meer mee (gelijk aan de app sinds beta44). Zonder pauzes geen verschil.
- **Tests:** `pytest` 97 passed. **Verwijderd/vervangen:** niets.
- **HAOS (03:45–04:00):** app bijgewerkt 0.6.13-beta3 → beta4 (met back-up vooraf). Integratie via Marketplace bijgewerkt `a1a14d4` → `28bc1f0` (0.6.6); HA Core herstart na `core/check`. Resultaat: config-entry `loaded`, 560 entiteiten (was 531; +29 pauzesensoren), 0 unavailable; pauzesensoren 0.0 (nog geen app met `pause_ms` gepubliceerd). Logboek: fouten alleen van andere integratie `custom_components.mass`, niet van DriveFlow.

### 2026-11-29: integratie installeerbaar via Home Assistant Marketplace

- **Doel:** op verzoek gebruiker de HA-integratie updates laten krijgen. Sinds HA 2026.11 is HACS ingebouwd als Marketplace, die `hacs.json` in de release vereist.
- **Nieuw:** `custom_components/driveflow/` (kopie van `Joost05/DriveFlow` `home_assistant/custom_components/driveflow` 0.6.5, incl. `brand/`), `hacs.json` (content_in_root false, homeassistant ≥ 2026.3.0). `manifest.json`: `documentation`/`issue_tracker` naar deze repo, `codeowners` `@Joost05` (verder ongewijzigd). README: Marketplace-instructie en afspraak releases `integration-vX.Y.Z`.
- **Let op:** de Marketplace volgt de nieuwste release van deze repo. Toekomstige datarelease (bijv. snelheidscatalogus) hier alleen als pre-release of in een andere repo.
- **Verwijderd/vervangen:** niets. Server-app ongewijzigd (0.6.13-beta3).

### 2026-11-29: v0.6.13-beta3 — logo's

- **Doel:** op verzoek gebruiker logo's voor de HAOS-app en de HA-integratie, in de stijl van het app-icoon (groen vlak, routelijn met twee punten).
- **Nieuw:** `driveflow_server/icon.png` (128×128) en `driveflow_server/logo.png` ("DriveFlow SERVER"); `branding/integration/` (icon, icon@2x, logo, logo@2x, dark_logo, dark_logo@2x) als bron voor de `brand/`-map van de integratie (HA ≥ 2026.3); `branding/source/*.svg`.
- **Gewijzigd:** versie 0.6.13-beta2 → 0.6.13-beta3 (`config.yaml`, `Dockerfile`, `server.py`, `test_in_place_upgrade.py`). Geen functionele wijziging; slug, poort, opties en `/data` ongewijzigd. Verwijderd: niets.
- **Tests:** lokaal `pytest` 93 passed.
- **Resultaat HAOS (03:10–03:20):** update 0.6.13-beta2 → beta3 via HA (met back-up vooraf) geïnstalleerd; app-pagina toont het nieuwe logo, draait. Integratie: `brand/` uit `branding/integration/` (@ `c9bd147`) in `/config/custom_components/driveflow/brand/` gezet, `manifest.json` 0.6.4 → 0.6.5 (overige bestanden md5-gelijk aan repo). HA Core herstart na `core/check`. `/api/brands/integration/driveflow/{icon,logo,dark_logo}.png` → HTTP 200; integratiepagina toont logo en versie 0.6.5; config-entry `loaded`, 531 entiteiten, 0 unavailable (91 unknown, o.a. voertuig 'grote bus' zonder data).

### 2026-11-29: testupdate v0.6.13-beta2

- **Doel:** op verzoek gebruiker aantonen dat de HAOS-app `9590afc0_driveflow_server` updates uit GitHub ontvangt. Geen functionele wijziging.
- **Gewijzigd:** versie 0.6.13-beta1 → 0.6.13-beta2 in `driveflow_server/config.yaml`, `Dockerfile` (label), `server.py` (`VERSION`), `test_in_place_upgrade.py` (versieverwachting). Slug, poort, opties en `/data` ongewijzigd. Verwijderd: niets.
- **Tests:** lokaal `pytest` 93 passed.
- **Resultaat HAOS (03:02):** na store-reload toonde HA update 0.6.13-beta1 → 0.6.13-beta2 voor `9590afc0_driveflow_server`; update met back-up vooraf geïnstalleerd. Log: `DriveFlow Server 0.6.13-beta2 ready on port 8098`. API: `/v1/status` version 0.6.13-beta2; 207 ritten, 2 apparaten, 19.905 segmenten, 53 plaatsen — ongewijzigd. Hiermee is de GitHub-koppeling aangetoond. Telefoon-sync na update nog door gebruiker te bevestigen.

### 2026-11-29: HAOS-installatie overgezet naar GitHub-app (met data)

- **Akkoord gebruiker:** plan (back-up, GitHub-app naast oude, data kopiëren, oude stoppen, niet verwijderen) en merge PR #5 (`fe5541e`, v0.6.13-beta1 op `main`).
- **HAOS 2026.11.0, uitgevoerd via HA-UI/Supervisor-API en Terminal & SSH:**
  - Veiligheidsback-up `722e1f5a` "DriveFlow Server voor overstap GitHub 2026-11-29" (local_driveflow_server, 220 MB, onversleuteld).
  - GitHub-app `9590afc0_driveflow_server` 0.6.13-beta1 geïnstalleerd (lokale build); opties (`api_token`, `geoapify_api_key`) 1-op-1 overgenomen van de lokale app.
  - Oude app `local_driveflow_server` gestopt, boot `manual`. **Niet verwijderd**; zijn `/data` is intact.
  - Data-overdracht: back-up bron `8476794c` (oude app, gestopt) en doel `4679b381` (nieuwe, lege app). In `/backup/dfmig/` de `data/`-map van de oude app (352 MB) in het archief van de nieuwe app gezet; `addon.json` en `image.tar` van de nieuwe app behouden; `4679b381.tar` vervangen door dit archief (origineel bewaard als `/backup/dfmig/4679b381.orig.tar`). Gedeeltelijke restore van `4679b381` op `9590afc0_driveflow_server`: job zonder fouten.
  - Nieuwe app gestart, boot `auto`. Log: `DriveFlow Server 0.6.13-beta1 ready on port 8098, database in /data`; provincie-index cached.
- **Controle via API (poort 8098, zelfde token):** `/v1/status` ok, 2 back-ups, 113.350.718 bytes; `/v1/sync/status` 207 ritten, 2 apparaten; `/v1/discovery/status` 19.905 segmenten (catalogus ha-road-discovery-nl-v0.18); `/v1/discovery/places/status` 53 plaatsen; `/v1/ha/summary` HTTP 200.
- **Niet gecontroleerd:** telefoon-app sync en HA-integratie na de overstap (zelfde poort/token, dus geen wijziging verwacht).
- **Open / toestemming nodig:** oude app `local_driveflow_server` verwijderen (pas na bevestiging dat alles werkt); tijdelijke bestanden in `/backup/dfmig/` (~700 MB) en de omgebouwde back-up `4679b381` (naam "DF migratie doel (nieuw, leeg)", bevat nu de data) opruimen.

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
