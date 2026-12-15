using Godot;
using OpenBike.Core.Ghosts;
using OpenBike.Core.Riders;
using OpenBike.Core.Session;
using OpenBike.Core.World;
using OpenBike.World;

namespace OpenBike;

// The ride's computer riders: the director (a Race the bots field, or the Ride with setting), the pack drawn by BotRiders, the rider
// steered across the road by the pack, the pace group's chatter, and the draft feel from the settings.
public partial class RideScene {
  BotDirector? _director; BotRiders? _bots; int _fakeBots; readonly List<BotView> _fake = []; // dev --bots-shot <n>: n made-up computer riders
  double _humanLeftM = TrafficPlan.RiderLeftM, _humanYaw; // the rider across the road, eased into a lane change as the bots are (PackRender)
  AmbientField.Emitter? _chatter; // the pace group chatting, moving with it
  int _botsMax, _botsFrames; double _botsSum; // dev --perf: how many were alive
  const float ChatterDb = -14, ChatterRangeM = 30; // quieter than walkers' (-10): it rides beside the rider for the whole ride

  /// <param name="race">The ride's race; null in a workout (a workout never races) or a free ride.</param>
  BotDirector? Director(RaceSetup? race) {
    var seed = Random.Shared.Next();
    if ((_director = BotPicker.Director(race, App.I.Settings, seed)) is { } d)
      GD.Print($"[bots] {d.Mode}{(d.Group is { } g ? $" {g.LevelWkg:0.0} W/kg" : "")}{(race is { Bots: > 0 } r ? $" field {r.Bots}" : "")}, seed {seed}");
    return _director;
  }

  void StartBots(BotDirector? d) {
    if (Arg(OS.GetCmdlineUserArgs(), "--bots-shot") is { } nb) _fakeBots = int.Parse(nb);
    if (Arg(OS.GetCmdlineUserArgs(), "--bots-line") is { } nl) { _fakeBots = int.Parse(nl); _fakeLine = true; } // RideSceneCamera.cs
    if (d is null && _fakeBots == 0) return;
    AddChild(_bots = new BotRiders(_track!, _world.Origin, WorldDetailLevel.For(App.I.Settings.WorldDetail).BotRigs)); // StartRide only: never roaming
    if (d?.Group is not null && _ambient is not null) _chatter = _ambient.AddEmitter("chatter_loop", Vector3.Zero, ChatterDb, ChatterRangeM);
  }

  // Before the rider is placed: where the pack has them across the road, eased (bots off: the main line, as before).
  void SteerRider(double dt) {
    if (_director is null) return;
    _session!.DraftFeelPct = App.I.Settings.DraftFeelPct; // Audio & world applies mid-ride
    var y = PackRender.Smooth(_humanLeftM, _director.Pack.HumanLateralM, PackRender.LateralK, dt);
    _humanYaw = PackRender.Smooth(_humanYaw, PackRender.YawInto(dt > 0 ? (y - _humanLeftM) / dt : 0, _snap!.SpeedKmh / 3.6), PackRender.LateralK, dt);
    _humanLeftM = y;
  }

  // After the camera has moved: the pack (or the dev fakes) and the group's chatter.
  void ShowBots(RideSnapshot snap, double dt) {
    if (_bots is null) return;
    if (_fakeBots > 0) {
      if (_fakeLine) FakeLine(_fake, _fakeBots, snap.RouteProgressM, _humanLeftM, snap.SpeedKmh / 3.6);
      else BotRiders.Fake(_fake, _fakeBots, snap.RouteProgressM, snap.SpeedKmh / 3.6, _simTime);
      _bots.Show(_fake, dt); return;
    }
    var views = snap.Bots ?? []; // read once a frame: the pack refills it on the next tick
    _bots.Show(views, dt, _rider!.GlobalPosition, _session!.Cursor); // a bot coming the other way rides clear of the oncoming cars
    if (_perf) { _botsFrames++; _botsSum += views.Count; _botsMax = Math.Max(_botsMax, views.Count); }
    if (_chatter is not null && views.Count > 0) { // the middle of the group (the pack keeps them in the order the group was placed)
      var m = views[views.Count / 2];
      _chatter.Position = At(_track!.Sample(m.ProgressM), 0, m.LateralM, _world.Origin).Origin + Vector3.Up * 1.5f;
    }
  }

  // Ghosts keep their lines (+0.4 / -0.4 m), but the pack can steer the rider to +0.75 m or 0: a ghost whose body overlaps the rider's
  // fades to a quarter of itself (its body to 0.1 alpha) while it does. With bots off the rider is always at 1.5 m: 1.1 m or more from
  // either ghost, so this never fires.
  const float GhostThroughK = 0.25f;
  bool RidesThrough(GhostView g) => _snap is { } s && _session!.Cursor.OnRoute && Math.Abs(g.DistanceM - s.RouteProgressM) < DraftModel.BikeLengthM
    && Math.Abs((g.Label == "PREV" ? TrafficPlan.PrevGhostLeftM : TrafficPlan.GhostLeftM) - _humanLeftM) < 2 * TrafficPlan.RiderHalfM;

  void EndBots() { _bots?.QueueFree(); _bots = null; _director = null; _chatter = null; _humanLeftM = TrafficPlan.RiderLeftM; _humanYaw = 0; }
}
