"""DriveFlow 0.3 — read-only detailed entities, one HA device per vehicle.

States are scalar, while route geometry remains in ZIP backups and details are
available through the authenticated server API. No old HA recorder is rewritten.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfLength, UnitOfTime
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.entity import DeviceInfo
from .const import DOMAIN

@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    unit: str | None = None
    icon: str | None = None
    device_class: SensorDeviceClass | None = None
    state_class: SensorStateClass | None = None
    historical: bool = False

KM = UnitOfLength.KILOMETERS
MIN = UnitOfTime.MINUTES
MEASURE = SensorStateClass.MEASUREMENT


def km(key, label, historical=False):
    return Metric(key,label,KM,'mdi:road-variant',SensorDeviceClass.DISTANCE,MEASURE,historical)

def minutes(key,label,historical=False):
    return Metric(key,label,MIN,'mdi:clock-outline',SensorDeviceClass.DURATION,MEASURE,historical)

def count(key,label,historical=False):
    return Metric(key,label,None,'mdi:counter',None,MEASURE,historical)

def number(key,label,unit=None):
    return Metric(key,label,unit,'mdi:chart-line',None,MEASURE)

def money(key,label):
    return Metric(key,label,'EUR','mdi:currency-eur',SensorDeviceClass.MONETARY)

def date(key,label):
    return Metric(key,label,None,'mdi:calendar-clock',SensorDeviceClass.TIMESTAMP)

def info(key,label):
    return Metric(key,label,None,'mdi:information-outline')

VEHICLE_METRICS = [
    km('odometer_km','Bevestigde kilometerstand'),
    km('odometer_confirmed_km','Smart Odometer bevestigde tellerstand'),
    km('odometer_gps_difference_km','Smart Odometer verschil GPS'),
    date('odometer_confirmed_at','Laatste kilometerbevestiging'),
    count('odometer_confirmation_count','Kilometerbevestigingen'),
    info('odometer_confirmed_source','Kilometerbevestiging bron'),
    info('odometer_has_photo','Kilometerfoto aanwezig'),
    km('km_today','GPS kilometers vandaag'),
    km('km_week','GPS kilometers deze week'),
    km('km_month','GPS kilometers deze maand'),
    km('km_total','GPS kilometers totaal'),
    km('historical_raw_km','HA historische kilometers bruto',True),
    km('historical_approved_km','HA historische kilometers verrekenbaar',True),
    km('combined_km_total','Totaal geregistreerde kilometers',True),
    minutes('minutes_today','Rijtijd vandaag'),
    minutes('minutes_week','Rijtijd deze week'),
    minutes('minutes_month','Rijtijd deze maand'),
    minutes('minutes_total','GPS rijtijd totaal'),
    minutes('historical_raw_minutes','HA historische rijtijd bruto',True),
    minutes('historical_approved_minutes','HA historische rijtijd verrekenbaar',True),
    minutes('combined_minutes_total','Totale geregistreerde rijtijd',True),
    Metric('pause_minutes_today','Pauzetijd vandaag',MIN,'mdi:coffee-outline',SensorDeviceClass.DURATION,MEASURE),
    Metric('pause_minutes_week','Pauzetijd deze week',MIN,'mdi:coffee-outline',SensorDeviceClass.DURATION,MEASURE),
    Metric('pause_minutes_month','Pauzetijd deze maand',MIN,'mdi:coffee-outline',SensorDeviceClass.DURATION,MEASURE),
    Metric('pause_minutes_total','Pauzetijd totaal',MIN,'mdi:coffee-outline',SensorDeviceClass.DURATION,MEASURE),
    count('trips_today','Ritten vandaag'),
    count('trips_week','Ritten deze week'),
    count('trips_month','Ritten deze maand'),
    count('trips_total','Ritten totaal'),
    count('historical_records','HA historische records',True),
    count('historical_review','HA historische records te controleren',True),
    km('private_km_today','Privé kilometers vandaag'),
    km('private_km_month','Privé kilometers deze maand'),
    km('private_km_total','Privé kilometers totaal'),
    km('business_km_today','Zakelijke kilometers vandaag'),
    km('business_km_month','Zakelijke kilometers deze maand'),
    km('business_km_total','Zakelijke kilometers totaal'),
    minutes('private_minutes_month','Privé rijtijd deze maand'),
    minutes('business_minutes_month','Zakelijke rijtijd deze maand'),
    count('private_trips_month','Privéritten deze maand'),
    count('business_trips_month','Zakelijke ritten deze maand'),
    km('avg_trip_km','Gemiddelde ritafstand'),
    number('max_speed_kmh','Hoogst geregistreerde snelheid','km/h'),
    date('last_trip_at','Laatste rit'),
    km('last_trip_distance_km','Laatste ritafstand'),
    minutes('last_trip_minutes','Laatste ritduur'),
    Metric('last_trip_pause_minutes','Laatste rit pauzetijd',MIN,'mdi:coffee-outline',SensorDeviceClass.DURATION,MEASURE),
    info('last_trip_from','Laatste vertrekadres'),
    info('last_trip_to','Laatste aankomstadres'),
    info('usage','Standaard categorie voertuig'),
    info('plate','Kenteken'),
    info('bluetooth','Bluetooth apparaat'),
    info('fuel_unit','Voorkeur verbruikseenheid'),
    number('fuel_consumption','Ingesteld brandstofverbruik'),
    number('fuel_price_eur_liter','Ingestelde literprijs','EUR/L'),
    count('fuel_events','Tankbeurten totaal'),
    count('fuel_receipt_count','Tankbonnen totaal'),
    date('fuel_receipt_last_at','Laatste tankbon'),
    info('fuel_receipt_last_station','Laatste tankstation'),
    number('fuel_receipt_last_eur_per_km','Tankkosten per kilometer','EUR/km'),
    number('fuel_liters','Getankte liters','L'),
    money('fuel_eur','Tankkosten totaal'),
    money('fuel_eur_month','Tankkosten deze maand'),
    number('fuel_last_eur_per_liter','Laatste literprijs','EUR/L'),
    number('fuel_last_consumption_l_100km','Werkelijk brandstofverbruik','L/100 km'),
    date('fuel_last_at','Laatste tankbeurt'),
    info('fuel_last_type','Laatste brandstofsoort'),
    info('fuel_last_note','Laatste tanknotitie'),
    count('maintenance_open','Open onderhoudspunten'),
    info('maintenance_next_label','Eerstvolgend onderhoud'),
    count('maintenance_done','Afgeronde onderhoudspunten'),
    date('maintenance_next_due_at','Eerstvolgend onderhoud (datum)'),
    km('maintenance_next_due_km','Eerstvolgend onderhoud (kilometerstand)'),
    date('parking_last_at','Laatst geparkeerd'),
    number('parking_accuracy_m','Parkeerlocatie nauwkeurigheid','m'),
    info('parking_source','Parkeerlocatie bron'),
]

SUMMARY_METRICS = [
    km('km_today','Kilometers vandaag'),km('km_week','Kilometers deze week'),
    km('km_month','Kilometers deze maand'),km('km_total','GPS kilometers totaal'),
    km('historical_raw_km','HA historische kilometers bruto',True),
    km('historical_approved_km','HA historische kilometers verrekenbaar',True),
    km('combined_km_total','Totaal geregistreerde kilometers',True),
    minutes('minutes_today','Rijtijd vandaag'),minutes('minutes_week','Rijtijd deze week'),
    minutes('minutes_month','Rijtijd deze maand'),minutes('minutes_total','Rijtijd totaal'),
    minutes('historical_approved_minutes','HA rijtijd verrekenbaar',True),
    minutes('combined_minutes_total','Rijtijd inclusief HA',True),
    Metric('pause_minutes_today','Pauzetijd vandaag',MIN,'mdi:coffee-outline',SensorDeviceClass.DURATION,MEASURE),Metric('pause_minutes_week','Pauzetijd deze week',MIN,'mdi:coffee-outline',SensorDeviceClass.DURATION,MEASURE),
    Metric('pause_minutes_month','Pauzetijd deze maand',MIN,'mdi:coffee-outline',SensorDeviceClass.DURATION,MEASURE),Metric('pause_minutes_total','Pauzetijd totaal',MIN,'mdi:coffee-outline',SensorDeviceClass.DURATION,MEASURE),
    count('trips_today','Ritten vandaag'),count('trips_week','Ritten deze week'),
    count('trips_month','Ritten deze maand'),count('trips_total','Ritten totaal'),
    count('historical_records','HA historische records',True),
    count('historical_review','HA historische records te controleren',True),
    count('fuel_events','Tankbeurten'),money('fuel_eur','Tankkosten totaal'),
    money('fuel_eur_month','Tankkosten deze maand'),
    count('maintenance_open','Open onderhoudspunten'),
]

SERVER_METRICS=[
    count('indexed_backups','Ingelezen back-ups'),
    date('last_sync_at','Laatste rit-synchronisatie'),
    date('generated_at','Laatste serverupdate'),
    info('version','Serverversie'),
]

DISCOVERY_METRICS = [
    count('road_segments_discovered', 'Ontdekte wegsegmenten'),
    count('road_segments_total', 'Wegsegmenten Nederland'),
    km('road_km_discovered', 'Ontdekte wegen'),
    km('road_km_total', 'Wegen Nederland'),
    km('road_km_today', 'Vandaag ontdekte wegen'),
    km('road_km_week', 'Deze week ontdekte wegen'),
    km('road_km_month', 'Deze maand ontdekte wegen'),
    count('road_segments_today', 'Vandaag ontdekte wegsegmenten'),
    count('road_segments_week', 'Deze week ontdekte wegsegmenten'),
    count('road_segments_month', 'Deze maand ontdekte wegsegmenten'),
    number('road_percentage', 'Ontdekte wegen percentage', '%'),
    count('places_discovered', 'Ontdekte plaatsen'),
    count('places_total', 'Woonkernen Nederland'),
    number('places_percentage', 'Ontdekte plaatsen percentage', '%'),
    count('places_today', 'Vandaag ontdekte plaatsen'),
    count('places_week', 'Deze week ontdekte plaatsen'),
    count('places_month', 'Deze maand ontdekte plaatsen'),
    info('last_place', 'Laatst ontdekte plaats'),
    date('last_place_at', 'Laatste plaatsontdekking'),
]

PROVINCE_NAMES = (
    'Drenthe', 'Flevoland', 'Friesland', 'Gelderland', 'Groningen',
    'Limburg', 'Noord-Brabant', 'Noord-Holland', 'Overijssel',
    'Utrecht', 'Zeeland', 'Zuid-Holland',
)
PROVINCE_METRICS = [
    km('road_km_discovered', 'wegen km ontdekt'),
    km('road_km_total', 'wegen km totaal'),
    number('road_percentage', 'wegen % ontdekt', '%'),
    count('places_discovered', 'plaatsen ontdekt'),
    count('places_total', 'plaatsen totaal'),
    number('places_percentage', 'plaatsen % ontdekt', '%'),
    number('percentage', 'voortgang', '%'),
]

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    sensors = [DriveFlowSensor(coordinator,'totals','all','DriveFlow totaal',metric)
               for metric in SUMMARY_METRICS]
    sensors.extend(DriveFlowSensor(coordinator,'server','server','DriveFlow Server',metric)
                   for metric in SERVER_METRICS)
    sensors.extend(DriveFlowSensor(coordinator,'discovery','server','DriveFlow Server',metric)
                   for metric in DISCOVERY_METRICS)
    for province in PROVINCE_NAMES:
        sensors.extend(DriveFlowSensor(coordinator, 'provinces', province,
                                       province, metric)
                       for metric in PROVINCE_METRICS)
    for category in ('Privé','Zakelijk','Onbekend'):
        for metric in SUMMARY_METRICS:
            if metric.key in ('km_today','km_week','km_month','km_total',
                              'minutes_today','minutes_week','minutes_month','minutes_total',
                              'trips_today','trips_week','trips_month','trips_total'):
                sensors.append(DriveFlowSensor(coordinator,'categories',category,f'DriveFlow {category}',metric))
    known=set()
    def add_vehicles():
        to_add=[]
        for v in (coordinator.data or {}).get('vehicles',[]):
            key=v.get('key')
            if not isinstance(key,str) or key in known:
                continue
            known.add(key)
            for metric in VEHICLE_METRICS:
                to_add.append(DriveFlowSensor(coordinator,'vehicles',key,v.get('name',key),metric))
        if to_add: async_add_entities(to_add)
    async_add_entities(sensors)
    add_vehicles()
    entry.async_on_unload(coordinator.async_add_listener(add_vehicles))

class DriveFlowSensor(CoordinatorEntity,SensorEntity):
    _attr_has_entity_name=True
    def __init__(self,coordinator,group,key,name,metric):
        super().__init__(coordinator)
        self.group,self.key,self.metric=group,key,metric
        # Preserve version 0.2 stable entity IDs for existing metrics.
        self._attr_unique_id=f'driveflow_{group}_{key}_{metric.key}'
        # Categories share the DriveFlow Server device, so their displayed
        # sensor names must include the scope. Keep unique IDs unchanged.
        # Vehicle names also remain identifiable in global entity lists.
        # Compact display labels without changing entity unique IDs or metrics.
        short_label = metric.label
        for old_text, new_text in (
            ('GPS kilometers', 'GPS km'),
            ('Kilometers deze maand', 'km maand'),
            ('Kilometers deze week', 'km week'),
            ('Kilometers vandaag', 'km vandaag'),
            ('Kilometers totaal', 'km totaal'),
            ('Rijtijd deze maand', 'rijtijd maand'),
            ('Rijtijd deze week', 'rijtijd week'),
            ('Rijtijd vandaag', 'rijtijd vandaag'),
            ('Rijtijd totaal', 'rijtijd totaal'),
            ('Ritten deze maand', 'ritten maand'),
            ('Ritten deze week', 'ritten week'),
            ('Ritten vandaag', 'ritten vandaag'),
            ('Ritten totaal', 'ritten totaal'),
        ):
            short_label = short_label.replace(old_text, new_text)
        scope = name.removeprefix('DriveFlow ')
        self._attr_name=(f'{scope} · {short_label}'
                         if group in ('totals','categories','vehicles','provinces')
                         else short_label)
        self._attr_native_unit_of_measurement=metric.unit
        self._attr_icon=metric.icon
        self._attr_device_class=metric.device_class
        self._attr_state_class=metric.state_class
        if group=='vehicles':
            self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,'vehicle_'+key)},
                name=f'DriveFlow {name}',manufacturer='DriveFlow',model='Voertuig',
                via_device=(DOMAIN,'server'))
        elif group=='provinces':
            self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,'province_'+key)},
                name=f'DriveFlow · {name}',manufacturer='DriveFlow',
                model='Road Discovery provincie',via_device=(DOMAIN,'server'))
        else:
            self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,'server')},
                name='DriveFlow Server',manufacturer='DriveFlow',model='HAOS')

    def _get_vehicle(self):
        return next((v for v in (self.coordinator.data or {}).get('vehicles',[])
                     if v.get('key')==self.key),None)

    @property
    def native_value(self):
        data=self.coordinator.data or {}
        if self.group=='vehicles': obj=self._get_vehicle()
        elif self.group=='server': obj=data
        elif self.group=='discovery': obj=data.get('discovery')
        elif self.group=='provinces':
            obj=next((p for p in (data.get('discovery') or {}).get('provinces', [])
                      if p.get('name') == self.key or
                      (self.key == 'Friesland' and p.get('name') == 'Fryslân')), None)
        elif self.group=='categories':obj=data.get('categories',{}).get(self.key)
        else:obj=data.get('totals')
        if not obj: return None
        if self.metric.historical and not data.get('indexed_backups'):
            return None
        value=obj.get(self.metric.key)
        if self.metric.device_class==SensorDeviceClass.TIMESTAMP and value:
            try:return datetime.fromisoformat(value)
            except (ValueError,TypeError):return None
        return value

    @property
    def extra_state_attributes(self):
        if self.group in ('discovery','provinces'):
            return {'bron':'DriveFlow Server; nieuwe ontdekkingen zonder HA Road Discovery-import',
                    'wegenkaart': (self.coordinator.data or {}).get('discovery', {}).get('catalog') if isinstance((self.coordinator.data or {}).get('discovery'), dict) else None}
        if self.group!='vehicles':
            return {'bron':'DriveFlow ritten; HA-brongegevens apart verwerkt'}
        v=self._get_vehicle() or {}
        if self.metric.key=='odometer_km':
            return {'bron':'handmatig bevestigd','bevestigd_op_ms':v.get('odometer_at_ms')}
        if self.metric.key=='parking_last_at':
            return {'lat':v.get('parking_lat'),'lon':v.get('parking_lon'),
                    'nauwkeurigheid_m':v.get('parking_accuracy_m'),
                    'alleen_laatst_geparkeerd':True}
        if self.metric.key=='last_trip_at':
            return {'vertrek':v.get('last_trip_from'),'aankomst':v.get('last_trip_to')}
        if self.metric.historical:
            return {'bron':'gevalideerde ZIP; HA-records worden conservatief verrekend',
                    'records_nog_te_controleren':v.get('historical_review')}
        return {}
