using System.Numerics;
using Kind = OpenBike.Core.World.WestLondon.Kind;

namespace OpenBike.Core.World;

/// <summary>Street elevations built at the actual width and height of the mapped wall.
/// Local x runs right as seen from the pavement, y is height and z points out to the street.</summary>
public sealed partial class WestElevation
{
    public readonly record struct Sign(string Name, Vector3 Position, float Width, float Height, int Colour);
    public readonly List<Sign> Signs = [];
    readonly MeshBuilders.Builder _mesh = new();
    public MeshData Mesh => _mesh.Build();
    public Vector3 Normal { get; }
    readonly Vector3 _origin, _right;
    readonly float _width, _height;
    readonly WestLondon.Site _site;
    const int Ivory = 0xfff0d3, Bath = 0xdbc5a6, Brick = 0xb46649, Stock = 0xb79567, White = 0xfff9ed,
        Slate = 0x465064, Ink = 0x203043, Green = 0x164940, Brass = 0xf6c66f, Red = 0xb72f32,
        Blue = 0x163776, Glass = 0x517185, Sky = 0x90b8ca, Steel = 0xafb9b9, Burgundy = 0x762334;

    public static IEnumerable<(int Wall, WestElevation Front)> Fit(Building b, Origin origin, Func<double, double, double> ground)
    {
        if (!WestLondon.Sites.TryGetValue(b.Id, out var sites)) yield break;
        var ring = b.Footprint;
        for (int i = 0; i < ring.Length; ++i)
        {
            var a = ring[i];
            var c = ring[(i+1) % ring.Length];
            double e = (a[0]+c[0])/2, n = (a[1]+c[1])/2;
            double de = c[0]-a[0], dn = c[1]-a[1], w = double.Hypot(de, dn);
            if (w < 3) continue;
            foreach (var site in sites)
            {
                if (double.Hypot(site.E-e, site.N-n) > 1.5) continue;
                double h = Math.Clamp(ground(e + .55*dn/w, n - .55*de/w), b.BaseH-.4, b.BaseH + Math.Min(3, b.HeightM*.2));
                // worldbuild writes counterclockwise exterior rings.
                yield return (i, new WestElevation(site, WorldFrame.ToLocal(e, n, h, origin.E, origin.N),
                    new((float)(dn/w), 0, (float)(de/w)), (float)w, (float)(b.BaseH+b.HeightM-h)));
            }
        }
    }

    WestElevation(WestLondon.Site site, Vector3 origin, Vector3 normal, float width, float height)
    {
        (_site, _origin, Normal, _width, _height) = (site, origin, normal, width, height);
        _right = Vector3.Cross(Vector3.UnitY, normal);
        switch (site.Design)
        {
            case Kind.Common or Kind.Market or Kind.Holland or Kind.Station or Kind.Rail or Kind.Gate: Station(); break;
            case Kind.Arcade or Kind.Oaks or Kind.Grocer: Centre(); break;
            case Kind.Circus: Circus(); break;
            case Kind.Broadcasting: Broadcasting(); break;
            case Kind.Toys: ToyStore(); break;
            case Kind.Church: Church(); break;
            case Kind.TownHall: TownHall(); break;
            case Kind.GrandHotel: GrandHotel(); break;
            case Kind.Theatre or Kind.Inn: Classical(); break;
            case Kind.Hotel or Kind.Office or Kind.Tower: Modern(); break;
            default: PublicHouse(); break;
        }
    }

    Vector3 P(float x, float y, float z) => _origin + x*_right + y*Vector3.UnitY + z*Normal;

    void Face(Vector3 a, Vector3 b, Vector3 c, Vector3 d, int colour)
    {
        var n = Vector3.Normalize(Vector3.Cross(b-a, c-a));
        int V(Vector3 v) => _mesh.Vert(v, n, (colour >> 16)/255f, (colour >> 8 & 255)/255f, (colour & 255)/255f, 0, 0);
        int i = V(a), j = V(b), k = V(c), l = V(d);
        _mesh.Tri(i, j, k, n);
        _mesh.Tri(i, k, l, n);
    }

    // Overlapping mouldings extend back into the wall. Omit the buried rear face.
    void Box(float x, float y, float w, float h, float front, int colour, float back = -.04f)
    {
        float l = x-w/2, r = x+w/2, t = y+h;
        var a = P(l,y,front); var b = P(r,y,front); var c = P(r,t,front); var d = P(l,t,front);
        var e = P(l,y,back); var f = P(r,y,back); var g = P(r,t,back); var j = P(l,t,back);
        Face(a,b,c,d,colour);
        Face(e,a,d,j,colour); Face(b,f,g,c,colour);
        Face(d,c,g,j,colour); Face(e,f,b,a,colour);
        if (back > 0 || t > _height || front < 0) Face(f,e,j,g,colour);
    }

    void Band(float y, float h, float face, int colour) => Box(0,y,_width-.02f,h,face,colour);
    void Back(int colour) => Box(0,-3,_width,_height+3,.03f,colour,-.16f);

    void Row(float pitch, Action<float,float> draw)
    {
        int count = Math.Max(1, (int)MathF.Round(_width/pitch));
        float span = _width/count;
        for (int i=0; i<count; ++i) draw((i+.5f-count/2f)*span, span);
    }

    void Pane(float x, float y, float w, float h, int frame = Ivory, bool warm = false, float z = .13f)
    {
        Box(x,y,w,h,z,frame);
        Box(x,y+.08f,w-.14f,h-.16f,z+.025f,warm ? 0xb16c43 : Glass);
        Box(x,y+h*.56f,w-.15f,h*.44f-.08f,z+.033f,warm ? 0xf6c478 : Sky);
        Box(x,y+.025f,.052f,h-.05f,z+.061f,frame);
        Box(x,y+h*.52f,w-.08f,.063f,z+.07f,frame);
    }

    void Name(float y, float w, float h, float z, int board, int type = White)
    {
        Box(0,y,w,h,z,board);
        if (_site.Name.Length > 0) Signs.Add(new(_site.Name,P(0,y+h*.5f,z+.025f),w*.92f,h*.76f,type));
    }

    void Roundel(float x, float y, float size)
    {
        const int slices = 36;
        Vector3 Ring(int i, float radius) => P(x+MathF.Cos(i*MathF.Tau/slices)*radius*size,
            y+MathF.Sin(i*MathF.Tau/slices)*radius*size, .82f);
        for (int i=0; i<slices; ++i) Face(Ring(i,.68f),Ring(i,1),Ring(i+1,1),Ring(i+1,.68f),Red);
        Box(x,y-.22f*size,2.36f*size,.44f*size,.87f,Blue,.73f);
        Signs.Add(new("UNDERGROUND",P(x,y,.89f),2.18f*size,.32f*size,White));
    }

    void MarketBridge()
    {
        // The station footprint is between the two OSM rail centrelines. The deck
        // spans Uxbridge Road about six metres above its surface in the EA DSM.
        Box(0,5.31f,9.54f,.65f,26,Slate,-5.4f);
        Box(0,5.89f,9.79f,.22f,26.1f,Steel,-5.36f);
        for (int side=-1; side<=1; side+=2)
        {
            Box(side*4.74f,5.44f,.23f,1.68f,26.15f,0x986457,-5.28f);
            Box(side*4.8f,6.99f,.34f,.24f,26.18f,Ivory,-5.29f);
            Box(side*4.78f,5.26f,.38f,.31f,26.21f,0x40687c,-5.34f);
            for (int i=0; i<12; ++i)
                Box(side*4.83f,5.4f,.27f,1.64f,2.32f*i,Ivory,2.32f*i-.15f);
            Box(side*4.26f,-1,.78f,6.32f,22.67f,Stock,20.61f);
            Box(side*4.25f,4.77f,1.07f,.48f,22.8f,Bath,20.55f);
        }
        for (int i=0; i<15; ++i) Box(0,5.07f,9.45f,.28f,1.62f*i+.33f,0x40687c,1.62f*i);
        Box(0,3.65f,9.19f,.39f,22.25f,Green,20.81f);
        for (int i=-4; i<=4; ++i)
            Box(i*.98f,3.04f,.955f,.63f,22.39f,i%2 == 0 ? Red : Ivory,20.64f);
    }

    void ShopDisplays(float x, float span, int accent)
    {
        Box(x,.22f,span-.2f,.43f,.3f,Ink);
        Box(x,2.65f,span-.18f,.13f,.34f,Slate);
        for (int i=0; i<3; ++i)
        {
            float dx = x + (i-1)*span*.255f;
            Box(dx,.62f,span*.21f,.61f+.16f*(i%2),.27f,i == 1 ? accent : Brass);
            Box(dx,1.38f,span*.22f,.094f,.31f,Ink);
            Box(dx,1.48f,span*.15f,.42f,.29f,i == 1 ? Ivory : accent);
            Box(dx,2.4f,span*.105f,.1f,.28f,White);
        }
    }

    void Circus()
    {
        Back(Ink);
        Row(3.5f,(x,s) => Pane(x,.12f,s-.18f,4.3f,Slate,true));
        float h = (_height-5)/3;
        int a = _site.Name.Length == 0 ? 0x175698 : 0xd42f36;
        Box(0,4.73f,_width-.04f,h,.58f,a);
        Box(0,4.79f+h,_width-.04f,h-.06f,.59f,0x1a839a);
        Name(4.82f+2*h,_width-.03f,h-.1f,.6f,a);
        for (int i=0; i<5; ++i)
        {
            float x = _width*(i-2)*.18f;
            Box(x,5+h,_width*.12f,h*(.18f+.14f*i),.63f,i%2 == 1 ? Brass : White);
            Box(x,5.16f+h*.11f*i,_width*.15f,h*.16f,.64f,0xff9857);
        }
    }

    void Broadcasting()
    {
        Back(Bath);
        Row(2.3f,(x,s) => {
            for (int i=0; i<8; ++i)
            {
                float step = (_height-5.3f)/8, y = 5+i*step;
                Pane(x,y,s*.66f,step*.67f,Steel);
                Box(x,y+step*.31f,s*.62f,.04f,.22f,White);
            }
            Pane(x,.65f,s*.72f,3.29f,Steel);
        });
        Band(_height-.57f,.32f,.54f,Ivory);
        Band(_height-4.19f,.27f,.41f,Slate);
        Band(4.28f,.19f,.43f,Ivory);
        if (_site.Name.Length == 0) return;
        for (int side=-1; side<=1; side+=2)
            Box(side*(_width*.5f-.41f),.13f,.66f,11.21f,.67f,Ivory);
        Box(0,.03f,4.88f,4.33f,.37f,Ink);
        Pane(0,.08f,4.03f,3.43f,Slate,false,.41f);
        Name(3.52f,5.18f,.96f,.85f,Ink);
    }

    void ToyStore()
    {
        Back(Ivory);
        UpperWindows(5.28f,3,Bath);
        Band(.05f,4.83f,.09f,Burgundy);
        Row(4.65f,(x,s) => {
            Pane(x,.12f,s-.32f,3.4f,Red,true);
            if (Math.Abs(x)>s) ShopDisplays(x,s,Red);
            Box(x,3.03f,s-.19f,.39f,1.16f,Red);
            for (int j=-2; j<=2; j++)
                Box(x+j*s*.16f,3.08f,s*.067f,.33f,1.19f,Ivory,.96f);
            Box(x,5.14f,.057f,2.59f,.76f,Brass,.66f);
            Box(x+.61f,6.41f,1.22f,1.26f,.75f,Red,.71f);
            Box(x+.6f,6.94f,1.17f,.18f,.78f,Brass,.74f);
        });
        Name(3.48f,_width-.08f,1.59f,.57f,Red);
        Band(_height-.33f,.34f,.38f,Ivory);
    }

    void Station()
    {
        var kind = _site.Design;
        bool glass = kind is Kind.Station or Kind.Rail;
        bool gate = kind == Kind.Gate;
        Back(kind switch { Kind.Market => Stock, Kind.Holland => Burgundy, Kind.Gate => Brick, _ => glass ? Steel : Bath });
        float w = _width, h = _height;
        if (gate) UpperWindows(4.5f,3,Ivory);
        else if (h > 6)
        {
            Row(glass ? 2.4f : 1.22f, (x,s) => {
                if (glass && x > 0 && x < w*.29f) return;
                Pane(x,4.36f,s-.12f,h-5.04f,glass ? Slate : Bath);
            });
            Band(h-.57f,.23f,glass ? 1.55f : .41f, glass ? Slate : Ivory);
            Band(h-.32f,.26f,glass ? 1.64f : .32f, glass ? Steel : Bath);
        }
        if (kind == Kind.Market) MarketBridge();
        float door = Math.Min(w-1,glass ? 10 : 6);
        Row(2.1f,(x,s) => Pane(x,.28f,s-.15f,2.87f,Ink));
        Box(0,-.18f,door,3.41f,.26f,Ink);
        for (int i=-1; i<=1; i++)
        {
            Pane(i*door*.31f,.04f,door*.285f,3.03f,Steel,false,.31f);
            Box(i*door*.28f,.09f,door*.23f,.94f,.41f,Steel);
            Box(i*door*.28f,.45f,door*.2f,.52f,.46f,Slate);
        }
        float canopy = Math.Min(w-.08f,glass || gate ? 11 : 18);
        Box(0,3.18f,canopy,.21f,1.52f,Slate);
        Name(3.39f,canopy,.78f,1.5f,kind == Kind.Rail ? Red : Blue);
        Box(0,4.18f,canopy,.12f,1.55f,Steel);
        if (kind != Kind.Rail && _site.Name.Length > 0)
        {
            float size = kind == Kind.Market ? .55f : Math.Min(w*.26f,1.03f);
            Roundel(glass ? w*.24f : 0,4.39f+size,size);
        }
    }

    void Centre()
    {
        bool grocer = _site.Design == Kind.Grocer, arcade = _site.Design == Kind.Arcade;
        Back(grocer ? Stock : arcade ? Brick : Slate);
        Row(4.7f,(x,s) => {
            Pane(x,.26f,s-.4f,3.37f,Ink,true);
            if (Math.Abs(x) > s*.6f) ShopDisplays(x,s,grocer ? Green : Burgundy);
            if (arcade)
            {
                for (int i=0; i<3; i++) Pane(x,4.94f+i*3.76f,s-.6f,3.65f,Slate);
                Box(x-s*.45f,.02f,.42f,_height-.1f,.47f,Brick);
                for (int i=0; i<4; ++i) Box(x-s*.45f,3.68f+i*3.74f,.46f,.37f,.5f,Ivory);
            }
        });
        if (!arcade && !grocer) UpperWindows(5,5,Steel);
        Band(_height-.32f,.33f,.34f,arcade ? Ivory : Slate);
        Band(3.61f,.24f,1.42f,Slate);
        Name(3.86f,_width-.09f,grocer ? 1.54f : 1.05f,1.36f,grocer ? Green : arcade ? Ink : Burgundy,grocer ? Brass : White);
        if (grocer && _site.Name.Length != 0)
        {
            Box(0,5.4f,.26f,2.53f,.58f,Green);
            Name(7.38f,11.36f,1.89f,.76f,Green,Brass);
        }
        if (grocer) Band(5.42f,.16f,1.4f,Brass);
        else if (arcade) Band(4.92f,.18f,1.4f,Brass);
    }

    void UpperWindows(float start, int rows, int trim)
    {
        float step = (_height-start-.5f)/rows;
        Row(2.75f,(x,s) => {
            for (int i=0; i<rows; ++i)
            {
                float y = start+i*step+.11f;
                Pane(x,y,s*.55f,step*.71f,trim);
                Box(x,y-.105f,s*.7f,.12f,.31f,trim);
                Box(x,y+step*.72f,s*.68f,.17f,.24f,trim);
            }
        });
    }

    void PublicHouse()
    {
        bool pub = _site.Design == Kind.Pub;
        uint seed = LondonFrontages.AppearanceSeed(_site.Name);
        int paint = (seed % 4) switch { 0 => Green, 1 => Burgundy, 2 => Ink, _ => 0x245356 };
        Back((seed % 3) switch { 0 => Brick, 1 => Stock, _ => Ivory });
        float y = Math.Min(3.15f,_height-.98f);
        if (_height > 5.5f) UpperWindows(y+.97f,Math.Max(1,(int)MathF.Round((_height-4)/3)),Ivory);
        Band(-.42f,y+.44f,.18f,paint);
        Row(2.26f,(x,s) => {
            bool door = Math.Abs(x) < s*.6f;
            Pane(x,door ? .12f : .69f,s-.32f,y-(door ? .25f : .83f),Brass,pub,.24f);
            if (!door && !pub && y > 2.9f) ShopDisplays(x,s,paint);
            Box(x-s*.46f,0,.15f,y,.39f,paint);
            Box(x-s*.46f,y-.25f,.23f,.18f,.42f,Brass);
        });
        Band(y-.07f,.09f,.48f,Brass);
        Name(y+.03f,_width-.06f,.73f,.43f,paint,pub ? Brass : White);
        Band(y+.77f,.14f,.58f,Brass);
        if (_height < 5.3f) return;
        if (!pub)
        {
            // Striped canvas awning and a hanging valance across the display windows.
            int panels = Math.Max(5, (int)MathF.Round(_width/.48f));
            float pitch = (_width-.12f)/panels;
            for (int i=0; i<panels; ++i)
            {
                float l = -.5f*_width+.06f+i*pitch, r = l+pitch;
                int colour = (i & 1) == 0 ? paint : Ivory;
                var a = P(l,y-.51f,1.3f); var b = P(r,y-.51f,1.3f);
                var c = P(r,y-.13f,.36f); var d = P(l,y-.13f,.36f);
                Face(a,b,c,d,colour);
                Face(b,a,d,c,colour);
                Face(P(l,y-.69f,1.3f), P(r,y-.69f,1.3f), b,a,colour);
            }
            return;
        }
        // Projecting signs and flower boxes are visible on the approach to a pub.
        if (_height > 6.5f)
        {
            Row(2.75f, (x,span) => {
                Box(x,4.02f,span*.6f,.24f,.53f,paint,.13f);
                Box(x,4.21f,span*.68f,.18f,.58f,0x355628,.12f);
                for (int j=-2; j<=2; ++j)
                {
                    float dx = x+j*span*.118f;
                    Box(dx,4.26f+(j&1)*.07f,.21f,.17f,.66f,
                        ((seed+(uint)(j+2))%3) switch { 0 => 0xe34f62, 1 => Ivory, _ => 0xf6a547 }, .36f);
                }
            });
        }
        float post = _width*.38f;
        Box(post,4.97f,.08f,.09f,1.47f,Ink);
        Box(post,4.04f,.13f,.96f,1.36f,Brass,.52f);
        Box(post,4.1f,.15f,.83f,1.31f,paint,.57f);
        Box(post,4.32f,.16f,.38f,1.11f,Brass,.77f);
    }

    /// <summary>A garden belongs to a fitted plot with enough setback, directly in view of the ride.
    /// Leave the path to the door open, reversing it with the mirrored gable.</summary>
    public static IEnumerable<(MeshData Wall, double[]? Tree)> Gardens(LondonWall wall, uint seed,
        Origin origin, Heightmap ground, LondonFrontages site, Func<double,double,double,bool> clear)
    {
        if (wall.Bay != LondonBay.WestHouse || wall.Width / wall.Count < 4.5) yield break;
        double pitch = wall.Width / wall.Count;
        for (int i = 0; i < wall.Count; ++i)
        {
            int elevation = LondonFrontages.Appearance(seed, wall, i).Variant;
            double along = (i+.5-wall.Count*.5)*pitch + (elevation == 1 ? 1 : -1)*1.12;
            double e = wall.East + along*wall.OutNorth, n = wall.North - along*wall.OutEast;
            if (!site.NearRoute(e,n,38)) continue;
            double radius = (pitch-2.65)*.5;
            for (int depth=9; depth>=4; --depth)
            {
                double x = e + wall.OutEast*depth, y = n + wall.OutNorth*depth;
                if (!site.GardenClear(x,y,radius+1.8) || !clear(x,y,radius+.3)) continue;
                double h = ground.HeightAt(x,y);
                if (Math.Abs(h-ground.HeightAt(e,n)) > 1.2) continue;
                var bed = new WestElevation(WorldFrame.ToLocal(x,y,h,origin.E,origin.N),
                    new((float)wall.OutEast,0,(float)-wall.OutNorth), (float)(radius*2), elevation, seed+(uint)i);
                double tx = x-1.55*wall.OutEast, ty = y-1.55*wall.OutNorth;
                double[]? tree = depth >= 6 && (seed+i)%3 != 0 && clear(tx,ty,2.6) && site.GardenClear(tx,ty,3)
                    ? [tx,ty,ground.HeightAt(tx,ty),6+(seed+i)%5] : null;
                yield return (bed.Mesh, tree);
                break;
            }
        }
    }

    WestElevation(Vector3 origin, Vector3 normal, float width, int elevation, uint seed)
    {
        (_origin, Normal, _width, _height) = (origin, normal, width, 2);
        _right = Vector3.Cross(Vector3.UnitY, normal);
        int masonry = elevation == 3 ? Ivory : elevation == 2 ? Stock : Brick;
        Box(0,-.63f,width,1.31f,.15f,masonry,-.19f);
        Box(0,.68f,width+.05f,.086f,.19f,Bath,-.22f);
        foreach (int side in new[] { -1, 1 })
        {
            float x = side*(width/2-.15f);
            Box(x,-.48f,.33f,1.56f,.25f,masonry,-.29f);
            Box(x,1.08f,.39f,.11f,.28f,Ivory,-.31f);
        }
        Box(0,-.45f,width-.41f,.72f,-.2f,0x6f9344,-2.78f);
        if (elevation == 3 || seed%4 == 0)
        {
            Box(0,1.21f,width-.25f,.049f,.039f,Ink,-.06f);
            for (float x = -.5f*width+.43f; x < .5f*width-.3f; x+=.21f)
                Box(x,.76f,.034f,.55f,.015f,Ink,-.025f);
        }
        else
        {
            int pieces = Math.Max(2,(int)(width/.65f));
            float span = (width-.45f)/pieces;
            for (int j=0; j<pieces; ++j)
            {
                float x = span*(j+.5f-pieces*.5f);
                float top = 1.04f+((seed+17*j)%5)*.066f;
                Box(x,.23f,span-.005f,top-.23f,-.25f,j%2 == 0 ? 0x497637 : 0x536f30,-1.04f);
                Box(x,top,span-.045f,.12f,-.31f,0x799b3e,-.98f);
            }
        }
    }

    void GrandHotel()
    {
        Back(Stock);
        Band(0,4.37f,.14f,Bath);
        Band(4.37f,.39f,.55f,Ivory);
        Band(_height-1.28f,.24f,.35f,Bath);
        Band(_height-.84f,.4f,.66f,Ivory);
        const int floors = 5;
        float step = (_height-6.13f)/floors;
        Row(2.77f,(x,s) => {
            bool entry = Math.Abs(x) < 1.48f*s;
            Pane(x,.12f,s*.78f,3.37f,entry ? Ink : Ivory,true,.22f);
            Box(x-s*.46f,.05f,s*.15f,4.19f,.32f,Ivory);
            for (int i=0; i<floors; ++i)
            {
                float y = 5+i*step;
                Pane(x,y,s*.49f,step*.72f,Ivory,i == 1 && x < -5);
                Box(x,y-.11f,s*.63f,.14f,.32f,Ivory);
                Box(x,y+step*.73f,s*.65f,.17f,.34f,Bath);
                if (i == 0)
                {
                    Box(x,y+step*.73f+.16f,s*.75f,.15f,.42f,Ivory);
                    Box(x,y-.17f,s*.81f,.16f,.72f,Bath);
                    for (int j=-3; j<=3; j++) Box(x+j*s*.109f,y-.02f,.045f,.8f,.69f,Ink,.62f);
                    Box(x,y+.76f,s*.79f,.08f,.71f,Ink,.61f);
                }
            }
            Box(x,_height-1.06f,.26f,.23f,.53f,Bath);
        });
        for (int s=-1; s<=1; s+=2)
        {
            Box(s*4.16f,0,.34f,3.47f,2.32f,Ink,1.98f);
            Box(s*4.16f,0,.53f,.59f,2.42f,Brass,1.88f);
        }
        Box(0,3.28f,9.25f,.2f,2.71f,Ink);
        Name(3.47f,9.19f,.71f,2.64f,Burgundy,Brass);
        Box(0,4.18f,9.27f,.08f,2.7f,Brass);
    }

    void Modern()
    {
        bool tower = _site.Design == Kind.Tower, hotel = _site.Design == Kind.Hotel;
        Back(tower ? Steel : hotel ? Bath : Slate);
        int floors = Math.Max(1,(int)MathF.Round((_height-4.3f)/3.1f));
        float step = (_height-4.3f)/floors;
        Row(3.2f,(x,s) => {
            Pane(x,.12f,s-.2f,3.12f,Slate,true);
            for (int i=0; i<floors; i++)
                Pane(x,4.5f+i*step,s*(hotel ? .59f : .91f),step*.77f,Ink);
            if (hotel) Box(x-s*.47f,4.26f,.18f,_height-4.32f,.34f,Brick);
        });
        for (int i=1; i<=floors; ++i)
        {
            float y = 4.3f+i*step-.21f;
            Band(y,.21f,tower ? .79f : .37f,White);
            if (tower && i < floors)
            {
                Band(y+.86f,.055f,.76f,Slate);
                Row(1.4f,(x,s) => Box(x,y+.19f,.042f,.68f,.74f,Slate,.68f));
            }
        }
        Band(3.27f,.16f,1.25f,Steel);
        Name(3.44f,_width-.09f,.8f,1.2f,hotel ? Burgundy : Ink);
    }

    void TownHall()
    {
        Back(Brick);
        Band(0,4.18f,.11f,Bath);
        Band(4.26f,.52f,.47f,Ivory);
        Band(_height-.69f,.51f,.66f,Ivory);
        Row(4.25f,(x,s) => {
            Box(x-s*.42f,.14f,.59f,_height-.87f,.38f,Bath);
            Pane(x,.55f,s*.57f,3.08f,Slate,false,.19f);
            Pane(x,5.24f,s*.57f,_height-6.94f,Ivory);
            for (int i=0; i<4; i++) Box(x,6.1f+1.6f*i,s*.56f,.05f,.22f,Ivory);
        });
        Box(0,.01f,10.7f,_height+1,.55f,Ivory);
        for (int j=-1; j<=1; j++)
        {
            Pane(j*2.8f,.09f,2.45f,3.95f,Ink,true,.64f);
            Pane(j*2.8f,6.04f,2.4f,5.36f,Bath,false,.65f);
        }
        Name(4.18f,11.15f,1.17f,1.29f,Bath,Ink);
        Box(0,_height+.88f,11.4f,.4f,.93f,Bath);
    }

    void Classical()
    {
        bool theatre = _site.Design == Kind.Theatre;
        Back(White);
        UpperWindows(4.58f,2,Ivory);
        Band(_height-.79f,.25f,.37f,Bath);
        Band(_height-.48f,.46f,.64f,White);
        Row(3.1f,(x,s) => {
            Pane(x,.18f,s*.73f,3.13f,Ink,true);
            Box(x-s*.42f,.14f,.33f,_height-.97f,.42f,Ivory);
            Box(x-s*.42f,_height-1.35f,.57f,.44f,.54f,Bath);
        });
        Band(3.41f,.27f,.95f,Bath);
        Name(3.69f,_width-.04f,.88f,.89f,theatre ? Burgundy : Ivory,theatre ? White : Ink);
        float centre = theatre ? 0 : _width*.35f;
        float w = theatre ? 7.5f : 3.1f;
        Box(centre,_height-.1f,w,2.47f,.46f,Ivory,-w*.86f);
        for (int i=-1; i<=1; ++i) Pane(centre+i*w*.3f,_height+.17f,w*.22f,1.88f,Bath,false,.52f);
        for (int j=0; j<7; ++j)
        {
            float span = w*(1.08f-.14f*j);
            Box(centre,_height+2.37f+j*.32f,span,.325f,span*.46f-w*.37f,Slate,-span*.46f-w*.37f);
        }
    }

    void Church()
    {
        Back(Stock);
        Row(4.7f,(x,s) => {
            Box(x-s*.42f,0,.48f,_height-.48f,.74f,Bath);
            Pane(x,2.3f,s*.52f,6.86f,Slate);
            for (int j=0; j<6; ++j) Box(x,9.15f+j*.34f,s*(.52f-.08f*j),.355f,.19f,Glass);
        });
        Band(_height-.48f,.41f,.42f,Bath);
        float x = -_width*.37f;
        Box(x,.03f,6.7f,25,.63f,Stock,-6.1f);
        for (int i=-1; i<=1; i+=2)
        {
            Box(x+3.1f*i,.02f,.68f,26.9f,.86f,Bath,-.44f);
            Box(x+1.24f*i,19.21f,1.74f,4.62f,.73f,Ink);
            for (int j=0; j<9; ++j) Box(x+1.24f*i,19.44f+j*.47f,1.81f,.12f,.8f,Slate);
        }
        for (int i=-2; i<=2; ++i) Box(x+i*1.5f,24.96f,.78f,1.05f,.75f,Bath,-6.16f);
        Box(x,18.34f,6.9f,.36f,.81f,Bath);
        Box(x,24.67f,6.91f,.31f,.83f,Bath);
    }
}
