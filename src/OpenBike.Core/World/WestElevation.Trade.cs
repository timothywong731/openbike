using System.Numerics;

namespace OpenBike.Core.World;

public sealed partial class WestElevation
{
    const int Zinc = 0xc9ccca, Iron = 0x353e42, Slab = 0xaca99f, Orange = 0xec5917;
    const string Chiswick = "osm-1237806831";

    public static IEnumerable<(int Wall, WestElevation Front)> Trade(Building b, FacadeTags? tags,
        Origin origin, Func<double,double,double> ground, LondonFrontages site, int quality,
        Func<double,double,double,bool> clear)
    {
        bool store = b.Id == Chiswick;
        if (!store && (tags is not { Listed: false, Use: "warehouse" or "industrial" or "retail", Units: <= 1,
                Levels: null or 1, Material: null or "modern" or "metal", Colour: null or "white" or "grey" }
            || b.HeightM is < 5 or > 11 || WestLondon.Sites.ContainsKey(b.Id))) yield break;
        var ring = b.Footprint;
        double area = 0, longest = 0;
        int main = 0;
        for (int i = 0; i < ring.Length; ++i)
        {
            var a = ring[i];
            var c = ring[(i+1)%ring.Length];
            area += a[0]*c[1]-a[1]*c[0];
            double length = double.Hypot(c[0]-a[0], c[1]-a[1]);
            if (length > longest) (main, longest) = (i, length);
        }
        if (area < 1200 || longest < 26) yield break; // twice the area of a CCW footprint
        for (int i = 0; i < ring.Length; ++i)
        {
            var a = ring[i];
            var c = ring[(i+1)%ring.Length];
            double e = (a[0]+c[0])/2, n = (a[1]+c[1])/2;
            double de = c[0]-a[0], dn = c[1]-a[1], w = double.Hypot(de,dn);
            if (w < .5 || !store && !site.NearRoute(e,n,85)) continue;
            double h = Math.Clamp(ground(e+.55*dn/w,n-.55*de/w),b.BaseH-.3,b.BaseH+.5);
            var front = new WestElevation(WorldFrame.ToLocal(e,n,h,origin.E,origin.N),
                new((float)(dn/w),0,(float)(de/w)), (float)w,(float)(b.BaseH+b.HeightM-h));
            bool entry = store ? double.Hypot(e-519280.6,n-178524.2) < 1 : i == main;
            bool retail = store || tags?.Use == "retail";
            front.Cladding(entry, retail, store, quality);
            if (store && w > 30 && de > 0 && e > 519290)
            {
                front.Box(0,3.1f,5.9f,4,.29f,Orange);
                front.Signs.Add(new("B&Q",front.P(0,5.1f,.33f),5.5f,3.6f,White));
            }
            // Keep the throughway and loading apron open. Test each paving bay on its own ground.
            if (w > 4 && (entry || store && de > 0 || !store && quality > 0))
            {
                int bays = (int)(w/2);
                float span = (float)(w/bays);
                for (int j=0; j<bays; ++j)
                {
                    float x = (j+.5f-bays*.5f)*span;
                    double pe = e+(dn*1.22-de*x)/w, pn = n-(de*1.22+dn*x)/w;
                    if (!site.GardenClear(pe,pn,1.85) || !clear(pe,pn,1.05)) continue;
                    float y = (float)(ground(pe,pn)-h);
                    if (Math.Abs(y) > .48) continue;
                    front.Box(x,y-.36f,span-.008f,.49f,2.22f,Slab);
                    bool door = entry && Math.Abs(x) < 2.1;
                    if (door) continue;
                    front.Box(x,y-.36f,span-.014f,.52f,2.4f,0xc6c1b6,2.21f);
                    if (entry || j%4 == 1)
                    {
                        front.Box(x,y+.13f,.16f,.94f,2.04f,Iron,1.88f);
                        front.Box(x,y+.87f,.17f,.1f,2.045f,0xf5c849,1.875f);
                    }
                    else if (store && j%4 == 3)
                        front.Box(x,y+.13f,1.45f,.54f,2.1f,0x928f88,1.5f);
                }
            }
            yield return (i,front);
        }
    }

    WestElevation(Vector3 origin, Vector3 normal, float width, float height)
    {
        (_origin,Normal,_width,_height) = (origin,normal,width,height);
        _right = Vector3.Cross(Vector3.UnitY, normal);
    }

    // East edge of the Chiswick car park, split around the mapped service road.
    public static readonly double[][][] Forecourt = [
        [[519324,178553],[519329.07,178526.55],[519330.16,178515.02],[519330.46,178509]],
        [[519331,178497],[519331.26,178493.43],[519331.01,178471.08]]];

    public static IEnumerable<MeshData> Boundary(Building b, Origin origin, Func<double,double,double> ground,
        LondonFrontages site, int quality)
    {
        if (b.Id != Chiswick) yield break;
        foreach (var line in Forecourt)
        foreach (var (e,n,te,tn,len) in Understorey.Sections(line, (e,n) => site.GardenClear(e,n,.46), .26))
        {
            var wall = new WestElevation(WorldFrame.ToLocal(e,n,ground(e,n),origin.E,origin.N),
                new((float)-tn,0,(float)-te),(float)len,1.85f);
            wall.Box(0,-.62f,(float)len,1.08f,.16f,0x846252,-.16f);
            wall.Box(0,.46f,(float)len,.09f,.2f,Slab,-.2f);
            wall.Box((float)len/2-.06f,.55f,.12f,1.29f,.07f,Iron,-.07f);
            wall.Box(0,1.64f,(float)len,.07f,.05f,Iron,-.05f);
            wall.Row(quality >= WorldDetailLevel.High ? .15f : .28f,
                (x,s) => wall.Box(x,.55f,.038f,1.22f,.024f,Iron,-.024f));
            yield return wall.Mesh;
        }
    }

    void Cladding(bool entry, bool retail, bool store, int quality)
    {
        Back(retail ? 0x794938 : 0x92604a);
        float baseY = _height*.31f;
        Band(baseY,_height-baseY,.083f,retail ? Zinc : Steel);
        Band(baseY-.09f,.11f,.145f,Iron);
        Band(_height-.17f,.18f,.16f,Slate);
        Row(5.8f,(x,s) => {
            Box(x-s*.46f,0,.14f,_height-.17f,.17f,Iron);
            if (quality >= WorldDetailLevel.High && s > 2)
                for (float k = .38f; k < s-.1f; k += quality > WorldDetailLevel.High ? .36f : .72f)
                    Box(x-s/2+k,baseY,.045f,_height-baseY-.17f,.118f,0xa7aeaf,.08f);
            if (!entry && s > 4 && !retail)
                Pane(x,_height-1.6f,s*.71f,.91f,Iron,false,.18f);
        });
        if (!entry) return;
        if (retail)
        {
            Row(2.1f,(x,s) => Pane(x,0,s-.03f,3.5f,Iron,false,.23f));
            Box(0,3.48f,_width,.33f,.64f,Iron);
            if (store)
            {
                Box(0,3.85f,_width,3.2f,.36f,Orange);
                Signs.Add(new("B&Q",P(0,5.45f,.4f),_width*.9f,3f,White));
                Box(0,3.52f,_width,.22f,2.2f,Iron);
                foreach (int side in new[] {-1,1})
                    Box(side*(_width/2-.19f),-.3f,.32f,3.83f,2.12f,Iron,1.8f);
            }
        }
        else
        {
            Box(0,-.2f,4.6f,4.4f,.21f,Iron);
            Box(0,0,4.3f,4.05f,.24f,Steel);
            for (float y=.2f; y<4; y+=.22f) Box(0,y,4.3f,.023f,.26f,Slate);
        }
    }
}
