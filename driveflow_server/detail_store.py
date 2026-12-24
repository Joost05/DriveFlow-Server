"""DriveFlow 0.3 detailed read model. No writes to trip/history originals."""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import json
import math
from sync_store import vehicle_key, CATEGORIES
import fuel_range
import live_trip


def _blank():
    return dict(km_today=0.,km_week=0.,km_month=0.,km_total=0.,
                minutes_today=0.,minutes_week=0.,minutes_month=0.,minutes_total=0.,
                trips_today=0,trips_week=0,trips_month=0,trips_total=0,
                km_private=0.,km_business=0.,km_unknown=0.,
                private_km_today=0.,private_km_month=0.,private_km_total=0.,
                business_km_today=0.,business_km_month=0.,business_km_total=0.,
                private_minutes_month=0.,business_minutes_month=0.,
                private_trips_month=0,business_trips_month=0,
                historical_raw_km=0.,historical_approved_km=0.,historical_raw_minutes=0.,
                historical_approved_minutes=0.,historical_records=0,historical_review=0,
                combined_km_total=0.,combined_minutes_total=0.,
                pause_minutes_today=0.,pause_minutes_week=0.,pause_minutes_month=0.,pause_minutes_total=0.,
                last_trip_pause_minutes=None,
                max_speed_kmh=None,avg_trip_km=None,last_trip_at=None,
                last_trip_distance_km=None,last_trip_minutes=None,
                last_trip_from=None,last_trip_to=None,
                fuel_events=0,fuel_liters=0.,fuel_eur=0.,fuel_eur_month=0.,
                fuel_last_at=None,fuel_last_type=None,fuel_last_note=None,fuel_last_eur_per_liter=None,fuel_last_consumption_l_100km=None,
                maintenance_open=0,maintenance_done=0,maintenance_due=False,maintenance_next_label=None,maintenance_next_due_at=None,
                maintenance_next_due_km=None,parking_lat=None,parking_lon=None,
                parking_last_at=None,parking_accuracy_m=None,parking_source=None)


def _round(g):
    for k,v in list(g.items()):
        if isinstance(v,float) and math.isfinite(v):
            g[k] = round(v,3)


def summary(db, tzname='Europe/Amsterdam'):
    tz=ZoneInfo(tzname); now=datetime.now(tz); today=now.date()
    week_start=today-timedelta(days=today.weekday())
    month=(today.year,today.month)
    vehicles={}; totals=_blank(); categories={cat:_blank() for cat in CATEGORIES}

    def vehicle(key,name=None):
        if key not in vehicles:
            vehicles[key]=dict(key=key,name=name or {'seat_leon':'SEAT Leon','vw_caddy':'VW Caddy'}.get(key,key),
                               usage='Onbekend',odometer_km=None,odometer_at_ms=None,
                               bluetooth=None,**_blank())
        return vehicles[key]

    for r in db.execute('SELECT key,name,usage,odometer_km,odometer_at_ms FROM sync_vehicles'):
        v=vehicle(r['key'],r['name']); v.update(usage=r['usage'],odometer_km=r['odometer_km'],odometer_at_ms=r['odometer_at_ms'])

    # Confirmed readings remain independent of GPS trip totals and estimates.
    for r in db.execute('SELECT vehicle_key,km,time_ms,difference_km,source,photo_name FROM odometer_events ORDER BY time_ms DESC'):
        v=vehicle(r['vehicle_key'])
        v['odometer_confirmation_count']=v.get('odometer_confirmation_count',0)+1
        if v.get('odometer_confirmed_at') is None:
            v['odometer_confirmed_at']=datetime.fromtimestamp(r['time_ms']/1000,timezone.utc).isoformat()
            v['odometer_confirmed_km']=r['km']
            v['odometer_confirmed_ms']=r['time_ms']
            # 0.6.13-beta9: always report the stored difference. Before, |difference| <= 1 km
            # became None, so an almost exact confirmation (SEAT Leon: -0.03 km) showed "unknown".
            diff=r['difference_km']
            v['odometer_gps_difference_km']=round(diff,1)+0.0 if isinstance(diff,(int,float)) and math.isfinite(diff) else None
            v['odometer_confirmed_source']=r['source'];v['odometer_has_photo']=bool(r['photo_name'])

    for r in db.execute('SELECT vehicle_key,time_ms,station,eur_per_km FROM fuel_receipts ORDER BY time_ms DESC'):
        v=vehicle(r['vehicle_key'])
        v['fuel_receipt_count']=v.get('fuel_receipt_count',0)+1
        if v.get('fuel_receipt_last_at') is None:
            v['fuel_receipt_last_at']=datetime.fromtimestamp(r['time_ms']/1000,timezone.utc).isoformat()
            v['fuel_receipt_last_station']=r['station']
            v['fuel_receipt_last_eur_per_km']=r['eur_per_km']

    for r in db.execute('SELECT * FROM sync_vehicle_meta'):
        v=vehicle(r['vehicle_key'])
        v.update(plate=r['plate'],bluetooth=r['bluetooth'],fuel_unit=r['fuel_unit'],
                 fuel_consumption=r['fuel_consumption'],fuel_price_eur_liter=r['fuel_price_eur_liter'],
                 tank_capacity_l=r['tank_capacity_l'] if 'tank_capacity_l' in r.keys() else None)

    # The same trip may exist in a full snapshot AND incremental sync: primary-key wins.
    # Imported synthetic HA trips must NOT be counted as GPS trips.
    trips={}
    for r in db.execute('SELECT * FROM snapshot_trips WHERE imported=0 AND (origin="manual" OR (distance_m>=100 AND max_speed>=10)) AND trip_id NOT IN (SELECT id FROM sync_deleted_trips)'):
        trips[r['trip_id']] = dict(id=r['trip_id'],key=r['vehicle_key'],category=r['category'],
          started=r['started_ms'],ended=r['ended_ms'],distance=r['distance_m'],
          speed=r['max_speed'],points=r['gps_points'],origin=r['origin'],
          start_address=r['start_address'],end_address=r['end_address'])
    for r in db.execute('SELECT * FROM sync_trips WHERE id NOT IN (SELECT id FROM sync_deleted_trips)'):
        item=trips.get(r['id'],{})
        pause_ms=r['pause_ms'] if 'pause_ms' in r.keys() and r['pause_ms'] else 0
        eco=r['eco_score'] if 'eco_score' in r.keys() else None
        trips[r['id']] = dict(item,id=r['id'],key=r['vehicle_key'],category=r['category'],
          started=r['started_ms'],ended=r['ended_ms'],distance=r['distance_m'],origin=r['origin'],
          pause=pause_ms,eco=eco,eco_json=r['eco_json'] if eco is not None else None,
          obd=r['obd_liters'] if 'obd_liters' in r.keys() else None,
          obd_source=r['obd_source'] if 'obd_liters' in r.keys() else None)
        vehicle(r['vehicle_key'],r['vehicle_name'])

    for t in trips.values():
        try:
            key=t['key']; cat=t['category'] if t['category'] in categories else 'Onbekend'
            dt=datetime.fromtimestamp(t['started']/1000,timezone.utc).astimezone(tz).date()
            total_minutes=max(0.,(t['ended']-t['started'])/60000.)
            # Rijtijd excludes parking pauses (app beta44+); pause reported separately.
            pause=min(total_minutes,max(0.,(t.get('pause') or 0)/60000.))
            minutes=total_minutes-pause
            km=max(0.,t['distance']/1000.)
            timestamp=datetime.fromtimestamp(t['ended']/1000,timezone.utc).isoformat()
        except (ValueError,KeyError,TypeError,OverflowError):
            continue
        v=vehicle(key)
        for obj in (v,totals,categories[cat]):
            obj['km_total']+=km; obj['minutes_total']+=minutes; obj['trips_total']+=1
            obj['pause_minutes_total']+=pause
            if dt==today:
                obj['km_today']+=km; obj['minutes_today']+=minutes; obj['trips_today']+=1
                obj['pause_minutes_today']+=pause
            if week_start<=dt<=today:
                obj['km_week']+=km; obj['minutes_week']+=minutes; obj['trips_week']+=1
                obj['pause_minutes_week']+=pause
            if (dt.year,dt.month)==month:
                obj['km_month']+=km; obj['minutes_month']+=minutes; obj['trips_month']+=1
                obj['pause_minutes_month']+=pause
        v[{'Privé':'km_private','Zakelijk':'km_business'}.get(cat,'km_unknown')]+=km
        if cat in ('Privé','Zakelijk'):
            prefix='private' if cat=='Privé' else 'business'
            v[prefix+'_km_total']+=km
            if dt==today:v[prefix+'_km_today']+=km
            if (dt.year,dt.month)==month:
                v[prefix+'_km_month']+=km
                v[prefix+'_minutes_month']+=minutes
                v[prefix+'_trips_month']+=1
        if t.get('speed'):
            # Database speed is recorded in km/h by the PointStore.
            v['max_speed_kmh']=max(v['max_speed_kmh'] or 0.,float(t['speed']))
        if v['last_trip_at'] is None or timestamp>v['last_trip_at']:
            v['last_trip_at']=timestamp;v['last_trip_distance_km']=km;v['last_trip_minutes']=minutes
            v['last_trip_pause_minutes']=pause
            v['last_trip_from']=t.get('start_address') or None
            v['last_trip_to']=t.get('end_address') or None

    # 0.6.13-beta13: a trip in progress (reported by the app every km / 60 s) counts in
    # km and driving time today/week/month/total of its vehicle and the totals, and in the
    # GPS odometer and range below. It disappears once the finished trip is synced.
    live_rows=live_trip.active(db)
    for r in live_rows:
        v=vehicle(r['vehicle_key'],r['vehicle_name'])
        km=max(0.,r['distance_m']/1000.); minutes=max(0.,r['drive_ms']/60000.)
        dt=datetime.fromtimestamp(r['started_ms']/1000,timezone.utc).astimezone(tz).date()
        for obj in (v,totals):
            obj['km_total']+=km; obj['minutes_total']+=minutes
            if dt==today: obj['km_today']+=km; obj['minutes_today']+=minutes
            if week_start<=dt<=today: obj['km_week']+=km; obj['minutes_week']+=minutes
            if (dt.year,dt.month)==month: obj['km_month']+=km; obj['minutes_month']+=minutes
        v.update(live_trip_active=True,live_trip_km=round(km,2),live_trip_minutes=round(minutes,1),
                 live_road=r['road'],live_place=r['place'],
                 live_updated_at=datetime.fromtimestamp(r['updated_ms']/1000,timezone.utc).isoformat(),
                 _live_started=r['started_ms'],_live_km=km)

    # 0.6.13-beta9: GPS odometer = latest confirmed reading + GPS km driven since then.
    # Base: the newest of the Smart Odometer confirmation and the vehicle's confirmed reading.
    for v in vehicles.values():
        base=None
        if v.get('odometer_confirmed_km') is not None and v.get('odometer_confirmed_ms'):
            base=(float(v['odometer_confirmed_km']),int(v['odometer_confirmed_ms']))
        if v.get('odometer_km') is not None and v.get('odometer_at_ms'):
            other=(float(v['odometer_km']),int(v['odometer_at_ms']))
            if base is None or other[1]>base[1]: base=other
        v['gps_odometer_km']=v['gps_odometer_base_km']=v['gps_odometer_base_at']=v['gps_odometer_since_km']=None
        if base is None: continue
        since=0.
        for t in trips.values():
            try:
                if t['key']==v['key'] and t.get('origin')!='manual' and int(t['started'])>=base[1]:
                    since+=max(0.,float(t['distance'])/1000.)
            except (KeyError,TypeError,ValueError): continue
        if v.get('_live_started') is not None and v['_live_started']>=base[1]:
            since+=v['_live_km']
        v['gps_odometer_base_km']=base[0]
        v['gps_odometer_base_at']=datetime.fromtimestamp(base[1]/1000,timezone.utc).isoformat()
        v['gps_odometer_since_km']=since
        v['gps_odometer_km']=base[0]+since

    for r in db.execute('SELECT * FROM snapshot_history'):
        v=vehicle(r['vehicle_key'])
        cat= v.get('usage','Onbekend')
        # HA source observations do not reliably encode a private/business category.
        # They are NOT allocated to a category unless the vehicle's usage is confirmed;
        # the source remains distinct from trip classifications.
        for obj in (v,totals):
            obj['historical_records']+=1;obj['historical_review']+=int(r['review'])
            if r['kind']=='km':
                obj['historical_raw_km']+=r['km'];obj['historical_approved_km']+=r['approved_km']
            elif r['kind']=='time':
                obj['historical_raw_minutes']+=r['minutes'];obj['historical_approved_minutes']+=r['approved_minutes']

    for t in (totals,*categories.values(),*vehicles.values()):
        t['combined_km_total']=t['km_total']+t['historical_approved_km']
        t['combined_minutes_total']=t['minutes_total']+t['historical_approved_minutes']
        t['avg_trip_km']=t['km_total']/t['trips_total'] if t['trips_total'] else None

    # Use newer incremental sync detail events when available, fallback to archived snapshot.
    for typ, table, cols in (
        ('fuel','snapshot_fuel',('event_id','vehicle_key','time_ms','odometer_km','liters','total_eur','fuel_type','note')),
        ('maintenance','snapshot_maintenance',('event_id','vehicle_key','label','due_at','due_km','done')),
        ('parking','snapshot_parking',('event_id','vehicle_key','time_ms','lat','lon','accuracy_m','source')),
    ):
        events={}
        replacements={r['device_id'] for r in db.execute(
            'SELECT device_id FROM sync_detail_scopes WHERE kind=?',(typ,))}
        for r in db.execute('SELECT * FROM '+table):
            if r['device_id'] in replacements:continue
            events[(r['device_id'],r['event_id'])] = dict(r)
        for r in db.execute('SELECT * FROM sync_details WHERE kind=?',(typ,)):
            data=json.loads(r['payload']);data['vehicle_key']=r['vehicle_key']
            events[(r['device_id'],r['event_id'])] = data
        by_v=defaultdict(list)
        fingerprints=set()
        for e in events.values():
            if typ=='fuel':
                fingerprint=(e['vehicle_key'],e.get('time_ms'),e.get('odometer_km'),e.get('liters'),e.get('total_eur'))
            elif typ=='maintenance':
                fingerprint=(e['vehicle_key'],e.get('label'),e.get('due_at'),e.get('due_km'),e.get('done'))
            else:
                fingerprint=(e['vehicle_key'],e.get('time_ms'),e.get('lat'),e.get('lon'))
            if fingerprint in fingerprints:continue
            fingerprints.add(fingerprint)
            by_v[e['vehicle_key']].append(e)
        for key,rows in by_v.items():
            v=vehicle(key)
            if typ=='fuel':
                rows.sort(key=lambda e:(e['time_ms'],e['event_id']))
                v['_fills']=rows
                v['fuel_events']=len(rows)
                v['fuel_liters']=sum(float(e['liters']) for e in rows)
                v['fuel_eur']=sum(float(e['total_eur']) for e in rows)
                v['fuel_eur_month']=sum(float(e['total_eur']) for e in rows if (
                  (lambda d:(d.year,d.month)==month)(datetime.fromtimestamp(e['time_ms']/1000,timezone.utc).astimezone(tz))))
                last=rows[-1];v['fuel_last_type']=last.get('fuel_type');v['fuel_last_note']=last.get('note')
                v['fuel_last_at']=datetime.fromtimestamp(last['time_ms']/1000,timezone.utc).isoformat()
                v['fuel_last_eur_per_liter']=float(last['total_eur'])/float(last['liters']) if last['liters'] else None
                # DF-08 (beta14): full-to-full instead of "last liters / km since previous fill",
                # which was wrong after a partial fill. Includes average, trend and history.
                v.update(fuel_range.consumption(rows))
            elif typ=='maintenance':
                remaining=[e for e in rows if not int(e['done'])]
                v['maintenance_open']=len(remaining);v['maintenance_done']=len(rows)-len(remaining)
                v['maintenance_next_label']=min(remaining,key=lambda e:(e.get('due_at') or 9999999999999,e.get('due_km') or 99999999)).get('label') if remaining else None
                nowms=int(datetime.now(timezone.utc).timestamp()*1000)
                odo=v.get('odometer_km')
                v['maintenance_due']=any((e.get('due_at',0)>0 and e['due_at']<=nowms)
                    or (e.get('due_km',0)>0 and odo is not None and e['due_km']<=odo)
                    for e in remaining)
                dates=[int(e['due_at']) for e in remaining if e['due_at']]
                kms=[float(e['due_km']) for e in remaining if e['due_km']]
                v['maintenance_next_due_at']=datetime.fromtimestamp(min(dates)/1000,timezone.utc).isoformat() if dates else None
                v['maintenance_next_due_km']=min(kms) if kms else None
            elif typ=='parking':
                last=max(rows,key=lambda e:e['time_ms'])
                v['parking_last_at']=datetime.fromtimestamp(last['time_ms']/1000,timezone.utc).isoformat()
                v['parking_lat']=last['lat'];v['parking_lon']=last['lon'];v['parking_accuracy_m']=last['accuracy_m']
                v['parking_source']=last.get('source')

    # beta16 (DF-09): eco score of the last scored trip, and distance-weighted week/month averages.
    for v in vehicles.values():
        scored=[t for t in trips.values() if t.get('key')==v['key'] and t.get('eco') is not None]
        v.update(eco_last_score=None,eco_last=None,eco_last_at=None,eco_week_avg=None,eco_month_avg=None,
                 eco_week_trips=0,eco_month_trips=0)
        if not scored: continue
        last=max(scored,key=lambda t:t['ended'])
        v['eco_last_score']=last['eco']
        try: v['eco_last']=json.loads(last['eco_json'])
        except (TypeError,ValueError): v['eco_last']=None
        v['eco_last_at']=datetime.fromtimestamp(last['ended']/1000,timezone.utc).isoformat()
        for label,keep in (('week',lambda d: week_start<=d<=today),('month',lambda d:(d.year,d.month)==month)):
            rows=[t for t in scored if keep(datetime.fromtimestamp(t['started']/1000,timezone.utc).astimezone(tz).date())]
            weight=sum(max(t['distance'],1.) for t in rows)
            if rows:
                v[f'eco_{label}_avg']=round(sum(t['eco']*max(t['distance'],1.) for t in rows)/weight,1)
                v[f'eco_{label}_trips']=len(rows)

    # beta16 (DF-10): measured fuel (OBD-II) of the last measured trip and this month.
    for v in vehicles.values():
        measured=[t for t in trips.values() if t.get('key')==v['key'] and t.get('obd') is not None]
        v.update(obd_last_liters=None,obd_last_l_100km=None,obd_last_at=None,obd_last_source=None,
                 obd_month_liters=None,obd_month_l_100km=None)
        if not measured: continue
        last=max(measured,key=lambda t:t['ended'])
        v.update(obd_last_liters=round(last['obd'],2),obd_last_source=last.get('obd_source'),
                 obd_last_at=datetime.fromtimestamp(last['ended']/1000,timezone.utc).isoformat())
        if last['distance']>=1000: v['obd_last_l_100km']=round(100*last['obd']/(last['distance']/1000),2)
        rows=[t for t in measured if (lambda d:(d.year,d.month)==month)(datetime.fromtimestamp(t['started']/1000,timezone.utc).astimezone(tz).date())]
        if rows:
            liters=sum(t['obd'] for t in rows); km=sum(t['distance'] for t in rows)/1000
            v['obd_month_liters']=round(liters,1)
            if km>=1: v['obd_month_l_100km']=round(100*liters/km,2)

    # 0.6.13-beta13: estimated fuel level and range from the last full fill-up.
    def km_since(key,live_started,live_km):
        def fn(time_ms):
            total=0.
            for t in trips.values():
                try:
                    if t['key']==key and t.get('origin')!='manual' and int(t['started'])>=time_ms:
                        total+=max(0.,float(t['distance'])/1000.)
                except (KeyError,TypeError,ValueError): continue
            if live_started is not None and live_started>=time_ms: total+=live_km
            return total
        return fn
    for v in vehicles.values():
        v.update(fuel_range.estimate(v.pop('_fills',[]),v.get('tank_capacity_l'),
                 km_since(v['key'],v.pop('_live_started',None),v.pop('_live_km',0.)),
                 v.get('fuel_consumption'),v.get('fuel_unit')))
        v.setdefault('live_trip_active',False)
        for f in ('live_trip_km','live_trip_minutes','live_road','live_place','live_updated_at'):
            v.setdefault(f,None)

    # Fleet totals for costs and service; month total of history stays separate.
    for v in vehicles.values():
        for field in ('fuel_events','fuel_liters','fuel_eur','fuel_eur_month','maintenance_open','maintenance_done'):
            totals[field]+=v[field]
        _round(v)
    _round(totals)
    for obj in categories.values():_round(obj)
    last_sync=db.execute('SELECT MAX(last_sync_at) FROM sync_devices').fetchone()[0]
    indexed=db.execute('SELECT COUNT(*) FROM snapshot_indexed').fetchone()[0]
    return {'version':'0.5.0','timezone':tzname,'generated_at':datetime.now(timezone.utc).isoformat(),
      'last_sync_at':last_sync,'indexed_backups':indexed,
      'vehicles':sorted(vehicles.values(),key=lambda x:x['key']),
      'totals':totals,'categories':categories,
      'source':'unique_completed_trips_plus_conservatively_reconciled_HA_history',
      'note':'Ruwe HA-observaties apart; alleen goedgekeurd ontbrekend HA-deel bij GPS-kilometers. Privé/zakelijk alleen per rit classificatie.'}


def list_trip_details(db,key=None,limit=50):
    limit=min(max(1,int(limit)),100)
    # Details without thousands of GPS points; those are only in the validated ZIP.
    data={}
    for r in db.execute('SELECT * FROM snapshot_trips WHERE imported=0 AND (origin="manual" OR (distance_m>=100 AND max_speed>=10)) AND trip_id NOT IN (SELECT id FROM sync_deleted_trips)'):
        data[r['trip_id']]=dict(r)
    for r in db.execute('SELECT id,vehicle_key,category,started_ms,ended_ms,distance_m,origin,pause_ms FROM sync_trips WHERE id NOT IN (SELECT id FROM sync_deleted_trips)'):
        item=data.get(r['id'],{});item.update(dict(trip_id=r['id'],vehicle_key=r['vehicle_key'],category=r['category'],
          started_ms=r['started_ms'],ended_ms=r['ended_ms'],distance_m=r['distance_m'],origin=r['origin'],
          pause_ms=r['pause_ms'] or 0))
        data[r['id']]=item
    rows=[v for v in data.values() if key is None or v.get('vehicle_key')==key]
    rows.sort(key=lambda x:x.get('started_ms',0),reverse=True)
    return rows[:limit]


def list_records(db,kind,key=None,limit=100):
    """Authenticated, bounded raw detail listing for future HA panels/diagnostics."""
    tables={'history':'snapshot_history','fuel':'snapshot_fuel',
            'maintenance':'snapshot_maintenance','parking':'snapshot_parking'}
    if kind not in tables:raise ValueError('onbekend recordtype')
    limit=min(max(int(limit),1),500)
    collected={}
    replacements=set()
    if kind!='history':
        replacements={r['device_id'] for r in db.execute(
           'SELECT device_id FROM sync_detail_scopes WHERE kind=?',(kind,))}
    for r in db.execute('SELECT * FROM '+tables[kind]):
        if r['device_id'] in replacements:continue
        if key is not None and r['vehicle_key']!=key:continue
        collected[(r['device_id'],r['record_id'] if kind=='history' else r['event_id'])]=dict(r)
    if kind!='history':
        for r in db.execute('SELECT * FROM sync_details WHERE kind=?',(kind,)):
            if key is not None and r['vehicle_key']!=key:continue
            row=json.loads(r['payload']);row.update(device_id=r['device_id'],vehicle_key=r['vehicle_key'])
            collected[(r['device_id'],r['event_id'])]=row
    order={'history':'date_key','fuel':'time_ms','maintenance':'due_at','parking':'time_ms'}[kind]
    result=list(collected.values())
    result.sort(key=lambda x:(x.get(order) or '') if kind=='history' else (x.get(order) or 0), reverse=True)
    return result[:limit]
