using System.Diagnostics;
using OpenBike.Core.Diagnostics;

namespace OpenBike.Core.Tests.Diagnostics;

public class LogQueueTests {
  // A streamed chunk's report line is posted from the main thread: a sink that stalls (a busy disk under Godot's print) must not hold it.
  [Fact] public async Task Post_ReturnsAtOnce_WhileTheSinkIsStalled_AndFlushWritesEveryLineInOrder() {
    using var gate = new ManualResetEventSlim(false);
    var started = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
    var written = new List<string>();
    var log = new LogQueue(l => { started.TrySetResult(); gate.Wait(); lock (written) written.Add(l); });
    try {
      log.Post("line 0");
      // Measure a stalled sink independently of thread pool startup under parallel test load.
      await started.Task.WaitAsync(TimeSpan.FromSeconds(30));
      var sw = Stopwatch.StartNew();
      for (var i = 1; i < 200; i++) log.Post($"line {i}");
      Assert.True(sw.ElapsedMilliseconds < 100, $"posting took {sw.ElapsedMilliseconds} ms with the sink stalled");
      Assert.False(log.Flush(50)); // still stalled
    } finally {
      gate.Set();
    }
    Assert.True(log.Flush());
    Assert.Equal(Enumerable.Range(0, 200).Select(i => $"line {i}"), written);
  }

  [Fact] public void ASinkThatThrows_LosesOnlyItsLine() {
    var written = new List<string>();
    var log = new LogQueue(l => { if (l == "bad") throw new IOException(); lock (written) written.Add(l); });
    log.Post("a"); log.Post("bad"); log.Post("b");
    Assert.True(log.Flush());
    log.Post("c"); // the writer starts again after going idle
    Assert.True(log.Flush());
    Assert.Equal(["a", "b", "c"], written);
  }
}
