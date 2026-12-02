import asyncio
from bleak import BleakScanner, BleakClient

def u(x): return f"0000{x}-0000-1000-8000-00805f9b34fb"
FTMS, CPS, CSC, HRS = u("1826"), u("1818"), u("1816"), u("180d")
NOTIFY = {u("2ad2"): "IndoorBikeData", u("2a63"): "CyclingPowerMeasurement",
          u("2a5b"): "CSCMeasurement", u("2a37"): "HeartRate", u("2ada"): "FTMSStatus",
          u("2ad3"): "TrainingStatus"}

async def main():
    found = await BleakScanner.discover(timeout=15, return_adv=True)
    print(f"== {len(found)} devices ==")
    targets = []
    for addr, (dev, adv) in found.items():
        name = adv.local_name or dev.name or ""
        su = [s.lower() for s in adv.service_uuids]
        print(addr, repr(name), adv.rssi, su, {k: v.hex() for k, v in adv.manufacturer_data.items()})
        if any(k in name.lower() for k in ("wattbike", "atom")) or any(s in su for s in (FTMS, CPS, HRS, CSC)):
            targets.append((dev, name))
    for dev, name in targets:
        print(f"\n#### CONNECT {name} {dev.address}")
        try:
            async with BleakClient(dev, timeout=20) as c:
                for s in c.services:
                    print("SERVICE", s.uuid, s.description)
                    for ch in s.characteristics:
                        val = ""
                        if "read" in ch.properties:
                            try:
                                b = bytes(await c.read_gatt_char(ch))
                                val = b.hex() + ("  '" + b.decode("utf-8", "replace") + "'" if all(31 < x < 127 for x in b) and b else "")
                            except Exception as e:
                                val = f"ERR {e}"
                        print("   CHAR", ch.uuid, ch.description, ch.properties, val)
                counts = {}
                def cb(name):
                    def f(_, data):
                        counts[name] = counts.get(name, 0) + 1
                        if counts[name] <= 5: print("   NOTIFY", name, bytes(data).hex())
                    return f
                subs = []
                for s in c.services:
                    for ch in s.characteristics:
                        if ch.uuid in NOTIFY and ("notify" in ch.properties or "indicate" in ch.properties):
                            try:
                                await c.start_notify(ch, cb(NOTIFY[ch.uuid])); subs.append(ch)
                            except Exception as e:
                                print("   SUB ERR", NOTIFY[ch.uuid], e)
                await asyncio.sleep(15)
                print("   NOTIFY COUNTS", counts)
        except Exception as e:
            print("   CONNECT ERR", type(e).__name__, e)

asyncio.run(main())
