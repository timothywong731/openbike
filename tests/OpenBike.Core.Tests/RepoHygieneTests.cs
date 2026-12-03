using Xunit;

namespace OpenBike.Core.Tests;

public class RepoHygieneTests
{
  static readonly string[] SkipDirs =
    { ".git", "bin", "obj", ".godot", ".venv", "build", "data", "world_data", ".superpowers", ".playwright-mcp", "node_modules" };
  static readonly string[] BinaryExts =
    { ".png", ".jpg", ".jpeg", ".glb", ".gltf-bin", ".bin", ".woff", ".woff2", ".ttf", ".otf", ".r32", ".u8", ".msi", ".exe", ".dll", ".pck", ".wav", ".ogg", ".ico", ".zip" };

  [Fact]
  public void NoReferenceAppTrademarkInRepo()
  {
    // the reference app's trademark, built without the literal so this file stays clean
    var needle = string.Concat("z", "w", "i", "f", "t");
    var root = AppContext.BaseDirectory;
    while (root != null && !File.Exists(Path.Combine(root, "OpenBike.sln")) && !Directory.Exists(Path.Combine(root, ".git")))
      root = Path.GetDirectoryName(root);
    Assert.NotNull(root);

    var hits = new List<string>();
    void Walk(string dir)
    {
      foreach (var d in Directory.EnumerateDirectories(dir))
      {
        var rel = Path.GetRelativePath(root, d).Replace(Path.DirectorySeparatorChar, '/');
        if (SkipDirs.Contains(Path.GetFileName(d)) || rel == "tools/godot") continue;
        if (Path.GetFileName(d).Contains(needle, StringComparison.OrdinalIgnoreCase)) hits.Add(rel + " (name)");
        Walk(d);
      }
      foreach (var f in Directory.EnumerateFiles(dir))
      {
        var rel = Path.GetRelativePath(root, f).Replace(Path.DirectorySeparatorChar, '/');
        if (Path.GetFileName(f).Contains(needle, StringComparison.OrdinalIgnoreCase)) hits.Add(rel + " (name)");
        if (BinaryExts.Contains(Path.GetExtension(f).ToLowerInvariant())) continue;
        var n = 0;
        foreach (var line in File.ReadLines(f))
        {
          n++;
          if (line.Contains(needle, StringComparison.OrdinalIgnoreCase)) hits.Add($"{rel}:{n}");
        }
      }
    }
    Walk(root);
    Assert.True(hits.Count == 0, "Trademark found:\n" + string.Join("\n", hits));
  }
}
