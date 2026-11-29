"""Read-only maintenance due binary sensor per DriveFlow vehicle."""
from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

async def async_setup_entry(hass,entry,async_add_entities):
    coordinator=entry.runtime_data; known=set()
    def add_vehicles():
        to_add=[]
        for v in (coordinator.data or {}).get('vehicles',[]):
            key=v.get('key')
            if key in known or not isinstance(key,str):continue
            known.add(key)
            to_add.append(DriveFlowMaintenanceDue(coordinator,key,v.get('name',key)))
        if to_add:async_add_entities(to_add)
    add_vehicles()
    entry.async_on_unload(coordinator.async_add_listener(add_vehicles))

class DriveFlowMaintenanceDue(CoordinatorEntity,BinarySensorEntity):
    _attr_has_entity_name=True
    _attr_name='Onderhoud nodig'
    _attr_device_class=BinarySensorDeviceClass.PROBLEM
    def __init__(self,coordinator,key,name):
        super().__init__(coordinator)
        self.key=key
        self._attr_unique_id=f'driveflow_vehicle_{key}_maintenance_due'
        self._attr_device_info=DeviceInfo(identifiers={(DOMAIN,'vehicle_'+key)},
            name=f'DriveFlow {name}',manufacturer='DriveFlow',model='Voertuig',
            via_device=(DOMAIN,'server'))
    @property
    def is_on(self):
        v=next((x for x in (self.coordinator.data or {}).get('vehicles',[])
               if x.get('key')==self.key),None)
        return bool(v['maintenance_due']) if v else None
