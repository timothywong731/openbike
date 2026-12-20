using OpenBike.Core.Devices;

namespace OpenBike.Core.Sensors;

/// <summary>Atom shifter notifications. One buffer per connection, drained by the game thread.</summary>
public sealed class WattbikeButtons {
  readonly Queue<BikeButton> _presses = new();
  BikeButton? _last;
  long _lastMs;
  int? _gear;
  public int? Gear { get { lock (_presses) return _gear; } }

  public void Receive(ReadOnlySpan<byte> frame, long nowMs) {
    if (frame.Length != 20 || frame[1] != 3) return;
    // Right Up and Down send the same 05 55 01. The following B6 reports the actual gear.
    if (frame[2] == 0xB6 && frame[3] is > 0 and <= 30) {
      lock (_presses) _gear = frame[3];
      return;
    }
    BikeButton? button = frame[2..5] switch {
      [0xC9, 4, 4] => BikeButton.Up,
      [0xC9, 2, 4] => BikeButton.Down,
      [0xC9, 1, 4] => BikeButton.Action,
      [5, 0x55, 4] => BikeButton.Mode,
      _ => null
    };
    if (button is null) return;
    lock (_presses) {
      // A held button repeats after 300 ms on the Atom, with a fresh packet number.
      bool repeat = button == _last && nowMs - _lastMs < 400;
      (_last, _lastMs) = (button, nowMs);
      if (!repeat) _presses.Enqueue(button.Value);
    }
  }

  public BikeButton? Read() {
    lock (_presses) return _presses.TryDequeue(out var b) ? b : null;
  }
}
