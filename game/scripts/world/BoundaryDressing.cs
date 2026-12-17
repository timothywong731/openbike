using Godot;
using OpenBike.Core.World;

namespace OpenBike.World;

/// <summary>Furniture 1.4's boundaries (plan §4.1.2, §4.4.4): the area's boundaries.json runs (OSM's fences, railings and walls by type,
/// R-FRONT's front gardens, works sites' hoardings) and StreetRules' guard rail, cut into 2 m sections by Core BoundarySections and
/// drawn as the type's section model (iron railing, railing on a dwarf wall, brick or stone wall, closeboard, palisade, chain-link or
/// weldmesh fence, front hedge, guard rail, Heras panel; one variant per run), with posts at every cut, gap and end, corners where a
/// run turns and gates in gate-wide gaps. Every section is tested at its ends and middle against the lane guard and the caller's
/// keep-outs, so a run across a ridden road is cut 2.2 m either side of it. Where boundaries.json is present it replaces the chunks'
/// untyped railings (which drew every wall as an iron railing); absent, those are drawn as before. OSM's hedges are Planting's. A
/// model a package has not built yet is left out. MultiMesh per tile and model with per-instance paint and wear (street_prop.gdshader).
/// Safe off the main thread: the steps add the nodes.</summary>
internal static class BoundaryDressing {
  const string File = "res://world_data/london_p1/boundaries.json";
  const float RailRange = 400;
  static readonly Lazy<BoundariesData> Data = new(() =>
    BoundariesData.Parse(Godot.FileAccess.FileExists(File) ? Godot.FileAccess.GetFileAsString(File) : null));
  static readonly Lazy<(BoundaryRun Run, double E0, double N0, double E1, double N1)[]> Boxed = new(() => [.. Data.Value.Runs
    .Where(r => !WestElevation.ReplacedQuay(r))
    .Select(r => (r, r.Pts.Min(p => p[0]), r.Pts.Min(p => p[1]), r.Pts.Max(p => p[0]), r.Pts.Max(p => p[1])))]);

  internal static void Quays(Steps steps, WorldKit kit, Origin origin, ChunkInfo chunk, Heightmap terrain, LaneGuard guard,
      Func<double,double,bool> owns, Func<double,double,bool> road, LineIndex kerbside) {
    var walls = new List<MeshData>();
    var lamps = new List<Transform3D>();
    foreach (var run in WestElevation.Quays) {
      if (!run.Pts.Any(p => p[0] >= chunk.E0-100 && p[0] < chunk.E1+100 && p[1] >= chunk.N0-100 && p[1] < chunk.N1+100)) continue;
      // Station the standards before selecting a chunk so both halves of a wall share the same spacing.
      double pitch = StreetRules.DolphinPitchM / 2;
      int standard = 0;
      foreach (var p in BoundarySections.Cut(run, (e,n) => !guard.Blocks(e,n,.6) && !road(e,n))) {
        if (p.Kind != BoundaryPieceKind.Section) continue;
        pitch += p.LengthM;
        bool lamp = pitch >= StreetRules.DolphinPitchM;
        if (lamp) {
          pitch -= StreetRules.DolphinPitchM;
          standard++;
        }
        if (!owns(p.E,p.N)) continue;
        // The smoothed terrain can start dropping several metres inland of a vertical quay.
        // Carry the flags back to level ground, stopping before the carriageway.
        double paving = .3;
        for (double reach = .6; reach <= 11; reach += .5) {
          double e = p.E-p.Tn*reach, n = p.N+p.Te*reach;
          if (road(e,n) || guard.Blocks(e,n,1)) break;
          paving = reach;
          if (reach >= 3.5 && terrain.HeightAt(e,n) >= p.H-.14) break;
        }
        bool ring = lamp && standard%4 == 1 || Math.Abs(p.N-179845) < p.LengthM/2 && Math.Abs(p.E-530346) < 3;
        walls.Add(WestElevation.Quay(p, origin, lamp, paving, kit.Quality > 0 && ring));
        kerbside.Add([[p.E-p.Te*p.LengthM/2,p.N-p.Tn*p.LengthM/2],[p.E+p.Te*p.LengthM/2,p.N+p.Tn*p.LengthM/2]],lamp ? .56 : .3);
        if (!lamp) continue;
        var v = WorldFrame.ToLocal(p.E,p.N,p.H+1.25,origin.E,origin.N);
        lamps.Add(new(Basis.LookingAt(new Vector3((float)-p.Tn,0,(float)-p.Te),Vector3.Up),new(v.X,v.Y,v.Z)));
      }
    }
    if (walls.Count == 0) return;
    var arrays = MeshConvert.Arrays(MeshBuilders.Merge(walls),out var centre);
    steps.Add(parent => {
      WorldLoader.Instance(parent,"ThamesQuay",arrays,centre,kit.Frontages?.LocalFinish ?? SceneryBuilder.KitMat,900,shadow:true);
      if (lamps.Count > 0 && kit.Urban.TryGetValue("embankment-dolphin-lamp",out var lamp))
        SceneryBuilder.Multi(parent,"QuayLamps",lamp,lamps,centre,600,shadow:true);
    });
  }

  /// <summary>Whether the area has boundaries.json (with any run): then the chunks' untyped railings are not drawn.</summary>
  internal static bool Available => Data.Value.Runs.Count > 0;

  /// <summary>The runs whose bounds come within <paramref name="m"/> of a chunk's.</summary>
  internal static IEnumerable<BoundaryRun> Near(ChunkInfo c, double m) =>
    Boxed.Value.Where(b => b.E1 >= c.E0 - m && b.E0 < c.E1 + m && b.N1 >= c.N0 - m && b.N0 < c.N1 + m).Select(b => b.Run);

  /// <summary>A run type's section models, a variant picked per run; its palette family.</summary>
  static (string[] Sections, string? Family) Type(string t, double h) => t switch {
    "iron-rail" => (["iron-rail", "hoop-fence", "finial-fence"], "railing"),
    "railing-on-wall" => (["railing-on-wall", "railing-on-wall-fleur", "railing-on-wall-plain"], "wall"),
    "dwarf-wall" => (h is > 0 and <= 0.75 ? ["dwarf-wall-brick-600", "dwarf-wall-saddle-600", "dwarf-wall-flat-600"]
      : ["dwarf-wall-brick-900", "dwarf-wall-saddle-900", "dwarf-wall-flat-900"], "wall"),
    "brick-wall-tall" => (["brick-wall-tall"], "wall"),
    "stone-parapet" => (["stone-parapet", "stone-parapet-plain"], "wall"),
    "fence-closeboard" => (h is > 0 and < 1.5 ? ["fence-closeboard-1200"] : ["fence-closeboard", "fence-closeboard-concrete", "fence-closeboard-trellis"], "fence"),
    "fence-palisade" => (["fence-palisade"], "fence"),
    "fence-chainlink" => (["fence-chainlink", "fence-chainlink-barbed"], "fence"),
    "fence-weldmesh" => (h is > 0 and < 2.1 ? ["fence-weldmesh-1800"] : ["fence-weldmesh"], "fence"),
    "fence-bowtop" => (["fence-bowtop"], "fence"),
    "front-hedge" => (["front-hedge-privet", "front-hedge-laurel"], "hedge"),
    "guard-rail-osm" or "guard-rail" => (["guard-rail", "guard-rail-visibility", "guard-rail-westminster"], "pgr"),
    "heras-panel" => (["heras-panel", "heras-panel-netting", "heras-panel-scrim"], "heras"),
    _ => ([], null),   // hedge: OSM's hedges are Planting's (vegetation.json)
  };

  /// <summary>A run type's post (end, cut, gap edge and pier), corner and gate models, null for none.</summary>
  static (string? Post, string? Corner, string? Gate) Fittings(string t, int seed) => t switch {
    "iron-rail" or "railing-on-wall" => ("rail-end", "rail-corner", "iron-gate"),
    "dwarf-wall" or "brick-wall-tall" => (seed % 3 == 0 ? "wall-pier-ball" : "wall-pier", seed % 3 == 0 ? "wall-pier-ball" : "wall-pier", t == "dwarf-wall" ? "iron-gate" : null),
    "guard-rail-osm" or "guard-rail" => ("guard-rail-end", null, null),
    "heras-panel" => ("heras-foot", "heras-foot", null),
    _ => (null, null, null),
  };

  /// <summary>Every model a boundary may draw (the kit keeps their arrays: StreetKit.Tinted copies them without reading them back).</summary>
  internal static IEnumerable<string> Models => new[] { "iron-rail", "railing-on-wall", "dwarf-wall", "brick-wall-tall", "stone-parapet",
      "fence-closeboard", "fence-palisade", "fence-chainlink", "fence-weldmesh", "fence-bowtop", "front-hedge", "guard-rail", "heras-panel" }
    .SelectMany(t => Type(t, 0).Sections.Concat(Type(t, 0.6).Sections).Concat(Type(t, 1.2).Sections)
      .Concat(Enumerable.Range(0, 3).SelectMany(k => new[] { Fittings(t, k).Post, Fittings(t, k).Corner, Fittings(t, k).Gate }).OfType<string>()))
    .Distinct();

  /// <summary>Adds the sections of <paramref name="runs"/> whose middle <paramref name="owns"/> (the chunk's), each kept where
  /// <paramref name="ok"/> holds at its ends and middle (the lane guard, the roads, the monuments...). <paramref name="took"/> gets each
  /// kept section's ends (BNG) and half thickness, for the kerbside kit to keep off. Returns the sections drawn.</summary>
  internal static int Add(Steps steps, IEnumerable<BoundaryRun> runs, WorldKit kit, Func<double, double, bool> ok, Func<double, double, bool> owns,
      Func<double, double, double, Vector3> L, string name, Action<(double E, double N), (double E, double N), double>? took = null,
      Func<double, double, bool>? monument = null) {
    var batches = new Dictionary<((int, int), string), (List<Transform3D> Xf, List<Color> Custom)>();
    var drawn = 0;
    foreach (var run in runs) {
      var (sections, family) = Type(run.T, run.H);
      var seed = (int)(PropVariation.Pcg(PropVariation.Seed("run:" + run.T, run.Pts[0][0], run.Pts[0][1])) >> 8);
      var there = sections.Where(kit.Urban.ContainsKey).ToArray();
      if (there.Length == 0) continue;
      var section = there[seed % there.Length];
      var (post, corner, gate) = Fittings(run.T, seed);
      var unit = (float)BoundarySections.Length(run.T);
      // a run's paint is the run's (a wall one colour), its wear and states each section's
      var paint = family is null ? null : PropVariation.For(family, run.Pts[0][0], run.Pts[0][1], new PropContext(StreetKit.Palette.Value));
      var pieces = BoundarySections.Cut(run, ok);
      // a run mostly inside a monument's clearing is the monument's own (the fences round Nelson's podium): all of it goes
      if (monument is not null && pieces.Count(p => p.Kind == BoundaryPieceKind.Section && monument(p.E, p.N)) * 2 > pieces.Count(p => p.Kind == BoundaryPieceKind.Section)) continue;
      foreach (var p in pieces) {
        if (!owns(p.E, p.N) || monument?.Invoke(p.E, p.N) == true) continue;
        var model = p.Kind switch { BoundaryPieceKind.Section => section, BoundaryPieceKind.Post => post, BoundaryPieceKind.Corner => corner, _ => gate };
        if (model is null || !kit.Urban.ContainsKey(model)) continue;
        var pos = L(p.E, p.N, p.H);
        var yaw = Basis.FromEuler(new Vector3(0, MathF.Atan2((float)p.Tn, (float)p.Te), 0));   // the model's X along the run
        var basis = p.Kind == BoundaryPieceKind.Section ? yaw * Basis.FromScale(new Vector3((float)p.LengthM / unit, 1, 1)) : yaw;
        var look = family is null ? null : PropVariation.For(family, p.E, p.N, new PropContext(StreetKit.Palette.Value));
        if (look is not null && paint is not null) look = look with { Paint = paint.Paint };
        var key = (SceneryBuilder.Tile(pos.X, pos.Z), model);
        if (!batches.TryGetValue(key, out var b)) batches[key] = b = ([], []);
        b.Xf.Add(new Transform3D(basis, pos)); b.Custom.Add(StreetKit.Custom(look));
        if (p.Kind == BoundaryPieceKind.Section) {
          drawn++;
          var half = p.LengthM / 2;
          took?.Invoke((p.E - p.Te * half, p.N - p.Tn * half), (p.E + p.Te * half, p.N + p.Tn * half), 0.15);
        }
      }
    }
    var shadow = kit.Detail == 2;
    foreach (var ((tile, model), (xf, custom)) in batches) {
      var n = $"{name}_{tile.Item1}_{tile.Item2}_{model}"; var centre = SceneryBuilder.TileCentre(tile);
      if (kit.Urban.TryGetValue(model + "-lod1", out var far)) steps.AddRange(SceneryBuilder.LodPropSteps(n, kit.Urban[model], far, xf, centre, shadow, RailRange, custom));
      else { var buffer = SceneryBuilder.Packed(xf, centre, custom); steps.Add(p => SceneryBuilder.Multi(p, n, kit.Urban[model], buffer, centre, RailRange, shadow, custom: true)); }
    }
    return drawn;
  }
}
