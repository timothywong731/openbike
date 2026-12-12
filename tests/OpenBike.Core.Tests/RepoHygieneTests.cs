using System.Diagnostics;
using System.Text.RegularExpressions;
using Xunit;

namespace OpenBike.Core.Tests;

public class RepoHygieneTests
{
  static readonly string[] SkipDirs =
    { ".git", "bin", "obj", ".godot", ".venv", "build", "data", "world_data", ".superpowers", ".playwright-mcp", "node_modules" };
  static readonly string[] BinaryExts =
    { ".png", ".jpg", ".jpeg", ".glb", ".gltf-bin", ".bin", ".woff", ".woff2", ".ttf", ".otf", ".r32", ".u8", ".msi", ".exe", ".dll", ".pck", ".wav", ".ogg", ".ico", ".zip" };

  static string Root()
  {
    var root = AppContext.BaseDirectory;
    while (root != null && !File.Exists(Path.Combine(root, "OpenBike.sln")) && !Directory.Exists(Path.Combine(root, ".git")))
      root = Path.GetDirectoryName(root);
    Assert.NotNull(root);
    return root;
  }

  /// <summary>What git tracks (git ls-files): the checks below are about what is committed, so the owner's git-ignored local files
  /// (the .env holding the ElevenLabs key, research notes) never trip them.</summary>
  static string[] TrackedFiles()
  {
    var git = new ProcessStartInfo("git", "ls-files -z") { WorkingDirectory = Root(), RedirectStandardOutput = true, UseShellExecute = false };
    using var p = Process.Start(git)!;
    var list = p.StandardOutput.ReadToEnd();
    p.WaitForExit();
    Assert.Equal(0, p.ExitCode);
    return list.Split('\0', StringSplitOptions.RemoveEmptyEntries);
  }

  [Fact]
  public void NoEnvFileIsTracked()
  {
    var hits = TrackedFiles().Where(f => Path.GetFileName(f) is ".env" || Path.GetFileName(f).StartsWith(".env.", StringComparison.Ordinal));
    Assert.Empty(hits);
  }

  [Fact]
  public void NoGoogleMapsLinkInRepo()
  {
    // The owner's rule (AGENTS.md, Rules): no Google Maps Platform content, Street View included, so no link to it either.
    var link = new Regex(@"maps\.google\.|google\.[a-z.]+/maps|goo\.gl/maps|maps\.app\.goo\.gl|maps\.googleapis\.com", RegexOptions.IgnoreCase);
    var root = Root();
    var hits = new List<string>();
    foreach (var rel in TrackedFiles())
    {
      var path = Path.Combine(root, rel);
      if (!File.Exists(path)) continue; // deleted in the working tree, not yet committed
      var bytes = File.ReadAllBytes(path);
      if (Array.IndexOf(bytes, (byte)0, 0, Math.Min(bytes.Length, 8000)) >= 0) continue; // binary, as git decides it
      var n = 0;
      foreach (var line in System.Text.Encoding.UTF8.GetString(bytes).Split('\n'))
      {
        n++;
        if (link.IsMatch(line)) hits.Add($"{rel}:{n}");
      }
    }
    Assert.True(hits.Count == 0, "Google Maps link found:\n" + string.Join("\n", hits));
  }

  [Fact]
  public void NoReferenceAppTrademarkInRepo()
  {
    // the reference app's trademark, built without the literal so this file stays clean
    var needle = string.Concat("z", "w", "i", "f", "t");
    var root = Root();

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
