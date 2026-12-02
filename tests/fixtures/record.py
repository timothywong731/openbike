import asyncio, struct, time, csv, sys
from bleak import BleakScanner, BleakClient
def u(x): return f"0000{x}-0000-1000-8000-00805f9b34fb"
IBD, CPM, CSC, HRM = u("2ad2"), u("2a63"), u("2a5b"), u("2a37")
rows, t0 = [], None

def ibd(d):
    f = struct.unpack_from("<H", d)[0]; i = 2; out = {}
    if not f & 1: out["spd_kmh"] = struct.unpack_from("<H", d, i)[0] / 100; i += 2
    if f & 2: i += 2
    if f & 4: out["cad_rpm"] = struct.unpack_from("<H", d, i)[0] / 2; i += 2
    if f & 8: i += 2
    if f & 16: i += 3
    if f & 32: i += 2
    if f & 64: out["pwr_w"] = struct.unpack_from("<h", d, i)[0]; i += 2
    return out
def cpm(d):
    f, p = struct.unpack_from("<Hh", d); out = {"cps_w": p}
    if f & 1: out["bal"] = d[4] / 2
    return out
def csc(d):
    f = d[0]; i = 1; out = {}
    if f & 1: out["wheel_revs"], out["wheel_t"] = struct.unpack_from("<IH", d, i); i += 6
    if f & 2: out["crank_revs"], out["crank_t"] = struct.unpack_from("<HH", d, i)
    return out
def hrm(d):
    return {"hr": struct.unpack_from("<H", d, 1)[0] if d[0] & 1 else d[1]}

def handler(name, fn):
    def h(_, data):
        rows.append({"t": round(time.monotonic() - t0, 2), "src": name, **fn(bytes(data)), "raw": bytes(data).hex()})
    return h

async def main():
    global t0
    bike = await BleakScanner.find_device_by_name("WattbikeAtom26109045", timeout=15)
    if not bike: sys.exit("bike not found")
    async with BleakClient(bike, timeout=20) as c:
        t0 = time.monotonic()
        for ch, n, fn in ((IBD, "ibd", ibd), (CPM, "cps", cpm), (CSC, "csc", csc)):
            await c.start_notify(ch, handler(n, fn))
        print("RECORDING 30s", flush=True)
        for s in range(30):
            await asyncio.sleep(1)
            last = {r["src"]: r for r in reversed(rows) if r["t"] > s - 1}
            i, p, k = last.get("ibd", {}), last.get("cps", {}), last.get("csc", {})
            print(f"{s+1:2d}s  pwr={i.get('pwr_w','-'):>4}W cps={p.get('cps_w','-'):>4}W bal={p.get('bal','-')}  cad={i.get('cad_rpm','-'):>5}rpm  spd={i.get('spd_kmh','-'):>5}km/h  crank_revs={k.get('crank_revs','-')}", flush=True)
    keys = sorted({k for r in rows for k in r})
    with open("ride_30s.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)
    ib = [r for r in rows if r["src"] == "ibd" and r.get("cad_rpm", 0) > 0]
    if ib:
        print(f"\nSUMMARY pedalling samples={len(ib)} avg_pwr={sum(r['pwr_w'] for r in ib)/len(ib):.0f}W max_pwr={max(r['pwr_w'] for r in ib)}W avg_cad={sum(r['cad_rpm'] for r in ib)/len(ib):.0f}rpm max_spd={max(r['spd_kmh'] for r in ib)}km/h")
    print("total notifications:", {s: sum(r['src'] == s for r in rows) for s in ('ibd', 'cps', 'csc')})
asyncio.run(main())
