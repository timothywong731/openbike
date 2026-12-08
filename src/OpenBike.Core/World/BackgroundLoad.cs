namespace OpenBike.Core.World;

/// <summary>A value read once in the background (the route map's data, from startup). A load that failed is started afresh by the next
/// Get, so one bad read doesn't leave its screen dead for the session. Get from one thread.</summary>
public sealed class BackgroundLoad<T>(Func<T> load) {
  Task<T> _task = Task.Run(load);
  public Task<T> Get() => _task.IsFaulted || _task.IsCanceled ? _task = Task.Run(load) : _task;
}
