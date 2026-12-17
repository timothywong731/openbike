using System.Numerics;

namespace OpenBike.Core.World;

public sealed partial class WestElevation
{
    // Thames-facing edges in BNG. Sample the pavement inland of the vertical drop. The DTM at the edge
    // is often the foreshore or the river bed. Breaks leave access to the piers. The stretch at Whitehall follows the landward edge of the outfall.
    public static IReadOnlyList<BoundaryRun> Quays { get; } = [
        new("stone-parapet",1,[
            [530342.5,179774.6,4.6], [530345.7,179824.6,4.6], [530351.6,179900.5,4.6],
            [530356,179944,4.6], [530361.5,179993.4,4.6], [530364.6,180005.1,4.6],
            [530370.7,180065,4.6], [530376.8,180100,4.6], [530386.8,180154.8,4.6],
            [530397.8,180204.8,4.6], [530402.2,180222.6,4.6], [530408.7,180241,4.6],
            [530420.9,180265.9,4.6], [530433.1,180295.5,4.6], [530450.4,180316.9,4.6],
            [530459,180339,4.6]],"quay"),
        new("stone-parapet",1,[
            [530463,180349,4.6], [530478.3,180391.8,4.6], [530487,180416,4.6]],"quay"),
        new("stone-parapet",1,[
            [530491.5,180430,4.6], [530509.7,180465.2,4.6], [530531,180498.1,4.6],
            [530553,180524,4.6], [530578,180560,4.6], [530606.3,180588.2,4.6],
            [530636.1,180613.3,4.6], [530669.2,180633.9,4.6], [530704.7,180649.3,4.6],
            [530736.8,180673.7,4.6], [530772,180692,4.6], [530806,180712,4.6],
            [530842.6,180726.8,4.6], [530880.3,180740.2,4.6], [530915,180751,4.6]],"quay"),
        new("stone-parapet",1,[
            [530924,180754,4.6], [530956.2,180763,4.6], [530994.7,180772.7,4.6],
            [531033.7,180780.5,4.6], [531079,180786,4.6]],"quay"),
        new("stone-parapet",1,[
            [531100,180788,4.6], [531144,180789.6,4.6], [531184,180787.6,4.6],
            [531201,180797.4,4.6], [531246,180798.4,4.6]],"quay"),
        new("stone-parapet",1,[
            [531254,180798.6,4.6], [531281.2,180799.4,4.6], [531345,180800.4,4.6],
            [531413.2,180801.7,4.6]],"quay"),
        new("stone-parapet",1,[
            [527336.4,177610.5,4.85], [527400,177625.7,4.85], [527480,177644.8,4.85],
            [527590.2,177671,4.85]],"quay"),
    ];

    public static bool ReplacedQuay(BoundaryRun run) => run.Src is "osm/way/159663101" or "osm/way/1453910407"
        or "osm/way/204032970" or "osm/way/1467972274" or "osm/way/908301691";

    public static MeshData Quay(BoundaryPiece p, Origin origin, bool lamp, double paving, bool ring = false)
    {
        var wall = new WestElevation(WorldFrame.ToLocal(p.E,p.N,p.H,origin.E,origin.N),
            new((float)-p.Tn,0,(float)-p.Te), (float)p.LengthM,0f);
        float w = (float)p.LengthM;
        const int granite = 0x938e81, coping = 0xb9b2a1;
        // Keep both faces down to low water, with a continuous backing behind the coping joints.
        wall.Box(0,-12,w+.06f,12.84f,.23f,granite,-.28f);
        wall.Box(0,.035f,w,.14f,.28f,0x77746b,-.31f);
        wall.Box(0,.8f,w+.035f,.08f,.265f,0x766f65,-.31f);
        wall.Box(0,.88f,w-.008f,.12f,.29f,coping,-.335f);
        if (paving > .5)
            wall.Box(0,-9,w+.02f,9.012f,(float)paving,Slab,.21f);
        if (lamp)
        {
            wall.Box(0,-.28f,.9f,1.39f,.49f,granite,-.49f);
            wall.Box(0,1.11f,1.04f,.14f,.54f,coping,-.54f);
        }
        if (ring)
        {
            float z = lamp ? .49f : .23f;
            wall.Box(0,.35f,.19f,.38f,z+.05f,Iron,z-.02f);
            Vector3 Loop(int i,int j)
            {
                float a = i*MathF.Tau/32, b = j*MathF.Tau/8;
                float radius = .315f+.066f*MathF.Cos(b);
                return wall.P(radius*MathF.Cos(a),.5f+radius*MathF.Sin(a),z+.09f+.066f*MathF.Sin(b));
            }
            for (int i=0; i<32; ++i)
                for (int j=0; j<8; ++j)
                    wall.Face(Loop(i,j),Loop(i+1,j),Loop(i+1,j+1),Loop(i,j+1),i%8 is 3 or 4 ? White : Orange);
        }
        return wall.Mesh;
    }
}
