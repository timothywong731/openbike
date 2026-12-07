namespace OpenBike.Core.Display;

/// <summary>The power graph's data: a fixed ring of one-second buckets on a clock the caller gives (the ride's, or a workout's). Each
/// bucket is the time-weighted mean power over its second and the last heart rate seen in it. A clock that stands still (a paused
/// workout) adds nothing; one that jumps (a skipped block) leaves a gap rather than filler.</summary>
public sealed class PowerHistory {
  /// <param name="T">The second on the caller's clock (whole seconds since its zero).</param>
  public readonly record struct Second(int T, int PowerW, int? Hr);

  const double MaxStepS = 1.5; // longer than any frame the ride allows (0.1 s cap): a jump of the clock, not riding
  readonly Second[] _ring;
  int _head, _count; // _head: where the next closed second goes
  double _lastT = double.NaN, _sumW, _weight; int _bucket, _hr = -1;

  public PowerHistory(int capacitySeconds) => _ring = new Second[Math.Max(1, capacitySeconds)];

  public int Capacity => _ring.Length;
  /// <summary>Closed seconds held, at most <see cref="Capacity"/>.</summary>
  public int Count => _count;
  /// <summary>Bumped each time a second closes: redraw when it changes.</summary>
  public int Version { get; private set; }

  /// <summary>Oldest first.</summary>
  public Second this[int i] {
    get {
      if ((uint)i >= (uint)_count) throw new ArgumentOutOfRangeException(nameof(i));
      return _ring[(_head - _count + i + _ring.Length) % _ring.Length];
    }
  }

  /// <summary>A frame: <paramref name="powerW"/> held since the previous call, up to <paramref name="timeS"/> on the caller's clock.</summary>
  public void Add(double timeS, int powerW, int? hr) {
    if (!double.IsFinite(timeS)) return;
    if (double.IsNaN(_lastT) || timeS - _lastT > MaxStepS) { Close(); Start(timeS); return; }
    if (timeS <= _lastT) return;
    if (hr is { } h) _hr = h;
    while (timeS >= _bucket + 1) { // the frame runs past this second: fill it to its end, close it, go on in the next
      Take(_bucket + 1 - _lastT, powerW); _lastT = _bucket + 1;
      Close(); _bucket++;
      if (hr is { } h2) _hr = h2;
    }
    Take(timeS - _lastT, powerW); _lastT = timeS;
  }

  void Take(double dt, int w) { if (dt > 0) { _sumW += w * dt; _weight += dt; } }
  void Start(double t) { _lastT = t; _bucket = (int)Math.Floor(t); _sumW = _weight = 0; _hr = -1; }

  void Close() {
    if (_weight > 1e-9) {
      _ring[_head] = new Second(_bucket, (int)Math.Round(_sumW / _weight), _hr >= 0 ? _hr : null);
      _head = (_head + 1) % _ring.Length; _count = Math.Min(_count + 1, _ring.Length); Version++;
    }
    _sumW = _weight = 0; _hr = -1;
  }
}
