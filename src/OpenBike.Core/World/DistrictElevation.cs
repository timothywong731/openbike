using System.Numerics;

namespace OpenBike.Core.World;

public sealed partial class WestElevation
{
    public enum Neighbourhood { Ealing, Acton, Bush, NottingHill, Kensington, Victoria, Chelsea, Putney,
        Barnes, Kew, Richmond, SouthBank, Regent }

    // Identify the facing street, not the street behind a corner shop. Distinguish repeated road names in BNG.
    public static Neighbourhood? District(string? street, double e, double n) => street switch
    {
        "Ealing Broadway" => Neighbourhood.Ealing,
        "Uxbridge Road" when e is > 517000 and < 518800 => Neighbourhood.Ealing,
        "Acton High Street" or "The Vale" or "Acton Lane" => Neighbourhood.Acton,
        "Uxbridge Road" when e is >= 518800 and < 522450 => Neighbourhood.Acton,
        "Shepherds Bush Green" or "Shepherd's Bush Green" or "Shepherds Bush Road" => Neighbourhood.Bush,
        "Uxbridge Road" when e is >= 522450 and < 524000 => Neighbourhood.Bush,
        "Notting Hill Gate" or "Holland Park Avenue" => Neighbourhood.NottingHill,
        "Kensington High Street" or "Kensington Road" or "Kensington Gore" or "Brompton Road" => Neighbourhood.Kensington,
        "Victoria Street" or "Buckingham Palace Road" or "Wilton Road" => Neighbourhood.Victoria,
        "King's Road" or "Oakley Street" or "Sydney Street" or "Chelsea Embankment" when e > 525500 => Neighbourhood.Chelsea,
        "Putney High Street" or "Putney Bridge Road" or "Upper Richmond Road" => Neighbourhood.Putney,
        "Lower Richmond Road" => e < 522900 ? Neighbourhood.Barnes : Neighbourhood.Putney,
        "Church Road" or "Castelnau" or "Barnes High Street" or "Vine Road" when n < 178800 => Neighbourhood.Barnes,
        "Kew Green" or "Kew Bridge Road" => Neighbourhood.Kew,
        "Kew Road" => n > 175520 ? Neighbourhood.Kew : Neighbourhood.Richmond,
        "George Street" or "The Quadrant" or "Hill Street" or "Hill Rise" or "Richmond Hill" when e < 519300 => Neighbourhood.Richmond,
        "Blackfriars Road" or "Waterloo Road" or "Westminster Bridge Road" or "South Bank" or "Upper Ground" or "Tooley Street" => Neighbourhood.SouthBank,
        "York Road" when e > 529000 => Neighbourhood.SouthBank,
        "Regent Street" => Neighbourhood.Regent,
        _ => null
    };

    public static WestElevation? StreetFront(Building b, LondonWall wall, FacadeTags? tags, Vector3 origin, float height)
    {
        if (wall.Width is < 3.6 or > 68 || height is < 4.6f or > 31 || wall.Bay is LondonBay.WestHouse or LondonBay.Mews ||
            wall.Bay is LondonBay.PutneyParade or LondonBay.RedMansion || // W5 albert-bridge: keep the local families (R17)
            tags?.Use is "church" or "chapel" or "garage" or "garages" or "shed" or "industrial" or "train_station" or "school" ||
            District(wall.Street,wall.East,wall.North) is not { } area) return null;
        // A district's own families win over the procedural neighbourhood front. The district is the building's, as Walls picks it.
        if (LocalDistricts.At(b.Footprint[0][0], b.Footprint[0][1]) is { } d && d.Name != "west" && d.Families.Contains(wall.Bay)) return null;
        var seed = LondonFrontages.AppearanceSeed(b.Id);
        // Preserve marked pubs and a share of the original four-elevation kit along each row.
        if (tags?.Shop == "pub" || (height >= 8 && seed % 5 == 1 && area != Neighbourhood.Regent)) return null;
        bool shop = LondonFacades.Shopfront(tags, seed, wall.Street) || tags is null &&
            wall.Bay is LondonBay.BrickShop or LondonBay.StoneArch or LondonBay.StockGrocer or LondonBay.LowShop or LondonBay.Parade;
        string name = shop && tags?.Shop != null && b.Name.Length is > 0 and <= 27 ? b.Name : "";
        var material = LondonArchitecture.For(b,wall.East,wall.North,tags).Masonry;
        return new WestElevation(area,origin,wall,height,shop,name,seed,material);
    }

    WestElevation(Neighbourhood area, Vector3 origin, LondonWall wall, float height, bool shop, string name,
        uint seed, LondonMasonry material)
    {
        _site = new(wall.East,wall.North,WestLondon.Kind.Shop,name);
        _origin = origin;
        Normal = new((float)wall.OutEast,0,(float)-wall.OutNorth);
        _right = Vector3.Cross(Vector3.UnitY,Normal);
        _width = (float)wall.Width;
        _height = height;
        bool stucco = area is Neighbourhood.NottingHill or Neighbourhood.Chelsea;
        bool grand = area is Neighbourhood.Regent or Neighbourhood.Kensington;
        bool village = area is Neighbourhood.Barnes or Neighbourhood.Kew or Neighbourhood.Richmond;
        bool warehouse = area == Neighbourhood.SouthBank && material is not (LondonMasonry.Glass or LondonMasonry.ModernStone);
        bool grid = !warehouse && (area is Neighbourhood.SouthBank or Neighbourhood.Victoria ||
            material is LondonMasonry.ModernStone or LondonMasonry.Glass);
        int paint = area switch
        {
            Neighbourhood.Ealing => seed%2 == 0 ? Green : Burgundy,
            Neighbourhood.Acton => seed%2 == 0 ? 0xad3e27 : 0x15536a,
            Neighbourhood.Bush => seed%2 == 0 ? 0x006e77 : 0x9e2330,
            Neighbourhood.NottingHill => seed%2 == 0 ? 0x326586 : 0x2e594c,
            Neighbourhood.Chelsea => seed%2 == 0 ? 0x896051 : 0x27403f,
            Neighbourhood.Putney => seed%2 == 0 ? 0x32706c : 0x1d303b,
            Neighbourhood.Barnes => seed%2 == 0 ? 0x698274 : 0x275066,
            Neighbourhood.Kew => 0x2b5141,
            Neighbourhood.Richmond => seed%2 == 0 ? Burgundy : 0x213b34,
            _ => seed%2 == 0 ? Ink : 0x583839
        };
        int fabric = material switch
        {
            LondonMasonry.RedBrick => seed%2==0 ? 0x964737 : Brick,
            LondonMasonry.StockBrick or LondonMasonry.Georgian => seed%2==0 ? Stock : 0x967253,
            LondonMasonry.Stucco => Ivory,
            LondonMasonry.Glass or LondonMasonry.ModernStone => Steel,
            _ => grand || stucco ? Ivory : Bath
        };
        int trim = village ? White : grand ? Bath : Ivory;
        Back(fabric);
        Band(-.55f,.88f,.12f,Slate);
        float floor = MathF.Min(height-.46f,grand || grid ? 4.48f : village ? 3.26f : 3.79f);
        int levels = Math.Clamp((int)MathF.Round((height-floor)/3.4f),0,7);
        float step = (height-floor-.32f)/Math.Max(1,levels);
        Band(height-.38f,.35f,grand ? .51f : .31f,trim);
        Band(height-.55f,.14f,.21f,grid ? Steel : Bath);
        if (levels > 0)
        {
            Band(floor-.09f,.19f,.33f,trim);
            if (grid) OfficeBay(area,floor,levels,step);
            else Row(warehouse ? 4.35f : grand ? 4.08f : village ? 3.15f : 3.46f,(x,w) => {
                float window = MathF.Min(w*.64f,warehouse ? 3.11f : grand ? 2.21f : 1.78f);
                if (warehouse || grand)
                    Box(x-w*.43f,floor+.1f,w*.095f,height-floor-.63f,.27f,warehouse ? Brick : Bath);
                for (int i=0;i<levels;i++)
                {
                    float bottom=floor+i*step+.16f*step, h=step*(i==levels-1 ? .57f : .67f);
                    Pane(x,bottom,window,h,warehouse ? Ink : trim);
                    Box(x,bottom-.09f,window+.23f,.13f,.29f,trim);
                    if (i==0 && !warehouse)
                        Box(x,bottom+h+.07f,window+.26f,.16f,.255f,area == Neighbourhood.Acton ? Brick : trim);
                    if (warehouse)
                        foreach (float sign in new[]{-1f,1f}) Box(x+sign*window*.24f,bottom,.061f,h,.207f,Ink);
                }
                if (area is Neighbourhood.Acton or Neighbourhood.Ealing or Neighbourhood.Kensington)
                    Box(x,height-.7f,.37f,.29f,.325f,area==Neighbourhood.Ealing ? Bath : Brick);
            });
            if (stucco || area==Neighbourhood.Regent)
            {
                Band(floor+.29f,.14f,.72f,trim);
                Band(floor+1.18f,.077f,.71f,Ink);
                Row(.33f,(x,_)=>Box(x,floor+.41f,.038f,.8f,.68f,Ink,.622f));
            }
        }
        if (shop)
        {
            Row(area==Neighbourhood.Bush ? 4.32f : grand ? 7.32f : 5.82f,(x,w)=>{
                Box(x,.17f,w-.12f,floor-1.04f,.16f,Ink);
                Box(x+w*.136f,.43f,w*.62f,floor-1.41f,.2f,Glass);
                Box(x-w*.329f,.05f,w*.24f,floor-1.06f,.206f,paint);
                Box(x-w*.329f,.64f,w*.175f,floor-1.81f,.23f,Sky);
                Box(x-w*.244f,.92f,.066f,.49f,.29f,Brass);
                Box(x-w*.47f,.04f,w*.058f,floor-.05f,.371f,paint);
                Box(x+w*.13f,.19f,w*.67f,.41f,.27f,paint);
                for(int j=0;j<3;j++)
                {
                    var dx=x+w*(j*.17f-.035f);
                    Box(dx,.64f,.126f*w,.54f+j*.16f,.241f,j==1 ? Brass : trim);
                }
                Box(x+w*.14f,floor-1.34f,w*.62f,.084f,.25f,Brass);
                if ((village || area is Neighbourhood.Ealing or Neighbourhood.Bush or Neighbourhood.Putney) && (seed&2)==0)
                    Awning(x,w-.15f,floor-.87f,paint);
            });
            Name(floor-.83f,_width-.09f,.68f,.39f,paint,grand ? Brass : White);
            Band(floor-.19f,.13f,.47f,grand ? Brass : trim);
        }
        else if (grid)
        {
            Row(3.18f,(x,w)=>{
                Box(x,.06f,w-.2f,floor-.24f,.16f,Glass);
                Box(x-w*.45f,-.1f,.16f,floor+.19f,.38f,Steel);
                Box(x,floor-.66f,w-.22f,.08f,.199f,Ink);
            });
            Band(floor-.35f,.19f,.79f,Slate);
        }
        else
        {
            if (stucco || grand) Band(.07f,floor-.18f,.095f,Ivory);
            Row(village ? 6.11f : 7.46f,(x,w)=>{
                float door=x-w*.286f;
                Box(door,-.09f,1.48f,2.88f,.17f,trim);
                Box(door,-.14f,1.17f,2.37f,.205f,paint);
                Box(door,2.28f,1.14f,.36f,.216f,Glass);
                Box(door,1.07f,.41f,.105f,.24f,Brass);
                Box(door,2.75f,1.71f,.16f,.37f,trim);
                Pane(x+w*.17f,.76f,w*.47f,floor-1.4f,trim);
                Box(x+w*.17f,.62f,w*.5f,.18f,.31f,trim);
            });
        }
    }

    void Awning(float x,float width,float top,int paint)
    {
        for(int i=0;i<9;i++)
        {
            float a=x+width*(i/9f-.5f), b=a+width/9;
            int color=i%2==0 ? paint : Ivory;
            Face(P(a,top-.32f,.98f),P(b,top-.32f,.98f),P(b,top,.18f),P(a,top,.18f),color);
            Face(P(a,top-.49f,.98f),P(b,top-.49f,.98f),P(b,top-.32f,.98f),P(a,top-.32f,.98f),color);
        }
    }

    void OfficeBay(Neighbourhood area,float floor,int levels,float step)
    {
        bool fins = area == Neighbourhood.Victoria;
        Row(fins ? 2.13f : 3.25f,(x,w)=>{
            Box(x,floor+.15f,w-.11f,_height-floor-.61f,.145f,Glass);
            Box(x-w*.45f,floor+.09f,.133f,_height-floor-.48f,fins ? .56f : .28f,fins ? Bath : Steel);
            for (int i=0;i<levels;i++)
                Box(x,floor+i*step+.31f,w-.25f,step*.58f,.17f,i%2==0 ? Sky : 0x678799);
        });
        for(int i=1;i<levels;i++) Band(floor+i*step-.1f,fins ? .18f : .48f,.34f,fins ? Slate : 0xb8b2a6);
    }
}
