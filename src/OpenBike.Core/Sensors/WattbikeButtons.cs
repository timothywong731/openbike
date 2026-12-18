using OpenBike.Core.Devices;

namespace OpenBike.Core.Sensors;

/// <summary>Atom left shifter notifications. One buffer per connection, drained by the game thread.</summary>
public sealed class WattbikeButtons {
  readonly Queue<BikeButton> _presses = new();
  BikeButton? _last;
  long _lastMs;

  public void Receive(ReadOnlySpan<byte> frame, long nowMs) {
    // The first byte counts packets. Ignore gear, wake and shifter status messages.
    if (frame.Length != 20 || frame is not [_, 0x03, 0xC9, var code, 0x04, ..]) return;
    BikeButton? button = code switch { 4 => BikeButton.Up, 2 => BikeButton.Down, 1 => BikeButton.Action, _ => null };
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
