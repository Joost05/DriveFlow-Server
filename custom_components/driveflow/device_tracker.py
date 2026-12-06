"""Last parked location, NOT a live car GPS feed."""
from __future__ import annotations
from homeassistant.components.device_tracker import TrackerEntity
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator=entry.runtime_data
    known=set()
    def add_vehicles():
        new=[]
        for v in (coordinator.data or {}).get('vehicles',[]):
            key=v.get('key')
            if key in known or not isinstance(key,str):continue
            known.add(key)
            new.append(DriveFlowParkedTracker(coordinator,key,v.get('name',key)))
        if new: async_add_entities(new)
    add_vehicles()
    entry.async_on_unload(coordinator.async_add_listener(add_vehicles))

class DriveFlowParkedTracker(CoordinatorEntity,TrackerEntity):
    _attr_has_entity_name=True
    _attr_name='Laatst geparkeerd'
    # Without an icon the HA map card shows initials of the name ("DVC").
    _attr_icon='mdi:car'
    # HA marks GPS trackers as diagnostic by default (meant to be linked to a
    # person). The default Map dashboard skips diagnostic entities, so the
    # parked cars did not show up there. These trackers stand on their own.
    _attr_entity_category=None
    def __init__(self,coordinator,key,name):
        super().__init__(coordinator)
        self.key=key
        self._attr_unique_id=f'driveflow_parked_{key}'
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,'vehicle_'+key)},
            name=f'DriveFlow {name}',manufacturer='DriveFlow',model='Voertuig',
            via_device=(DOMAIN,'server'))
    @property
    def _vehicle(self):
        return next((v for v in (self.coordinator.data or {}).get('vehicles',[])
                     if v.get('key')==self.key),{})
    @property
    def latitude(self):return self._vehicle.get('parking_lat')
    @property
    def longitude(self):return self._vehicle.get('parking_lon')
    @property
    def location_accuracy(self):return self._vehicle.get('parking_accuracy_m') or 0.0
    @property
    def extra_state_attributes(self):
        v=self._vehicle
        return {'laatst_geparkeerd':v.get('parking_last_at'),'geen_live_gps':True}
