using System.Globalization;

namespace OpenBike.Core.Rides;

/// <summary>A ride's screenshots: JPGs beside its files, named after it ("20261211-093000-shot-01.jpg" beside "20261211-093000.fit").
/// The recorder names the ride when it starts (its partial), so a shot is the ride's from the moment it is taken: nothing moves at
/// save, a crash keeps the shots beside the partial that recovery turns into the FIT, and a discarded ride deletes them (RideRecorder).</summary>
public static class RideShotFiles
{
    /// <summary>The most a ride keeps (two-digit numbers): a key held down can't fill the disk.</summary>
    public const int Max = 99;
    const string Mid = "-shot-", Ext = ".jpg", Tmp = ".tmp";

    /// <summary>The ride's stem (its files' path without the extension) from its FIT.</summary>
    public static string StemOf(string fitPath) => Path.Combine(Path.GetDirectoryName(fitPath) ?? "", Path.GetFileNameWithoutExtension(fitPath));

    public static string PathFor(string stem, int n) => stem + Mid + n.ToString("00", CultureInfo.InvariantCulture) + Ext;

    /// <summary>The ride's shots in the order taken (by number); no other file, not even a half-written one.</summary>
    public static IReadOnlyList<string> Of(string stem) =>
        Numbered(stem).Where(x => x.N > 0).OrderBy(x => x.N).Select(x => x.Path).ToArray();

    /// <summary>The next shot's number: one past the highest on disk (a deleted one's is not reused), or 0 once the ride has Max.</summary>
    public static int NextNumber(string stem) => Numbered(stem).Select(x => x.N).DefaultIfEmpty(0).Max() is var n && n >= Max ? 0 : n + 1;

    /// <summary>Writes a shot whole or not at all: a temp file, flushed to the disk, then renamed. A crash mid-write leaves only the
    /// temp file (Delete and the next ride's numbering ignore it), never a broken JPG under a shot's name.</summary>
    public static void Write(string path, byte[] jpg)
    {
        var tmp = path + Tmp;
        using (var fs = new FileStream(tmp, FileMode.Create, FileAccess.Write)) { fs.Write(jpg); fs.Flush(flushToDisk: true); }
        File.Move(tmp, path, overwrite: true);
    }

    /// <summary>A discarded ride: its shots and any temp file a crash left. A file that can't be deleted stays (best effort).</summary>
    public static void Delete(string stem)
    {
        if (Path.GetDirectoryName(stem) is not { Length: > 0 } dir || !Directory.Exists(dir)) return;
        foreach (var p in Directory.GetFiles(dir, Path.GetFileName(stem) + Mid + "*"))
            if (Number(p, Path.GetFileName(stem)) > 0 || p.EndsWith(Ext + Tmp, StringComparison.OrdinalIgnoreCase))
                try { File.Delete(p); } catch (IOException) { } catch (UnauthorizedAccessException) { }
    }

    static IEnumerable<(string Path, int N)> Numbered(string stem)
    {
        if (Path.GetDirectoryName(stem) is not { Length: > 0 } dir || !Directory.Exists(dir)) return [];
        var name = Path.GetFileName(stem);
        return Directory.GetFiles(dir, name + Mid + "*" + Ext).Select(p => (p, Number(p, name)));
    }

    // "<name>-shot-<digits>.jpg" -> the number, else 0
    static int Number(string path, string name)
    {
        var f = Path.GetFileName(path);
        if (!f.StartsWith(name + Mid, StringComparison.Ordinal) || !f.EndsWith(Ext, StringComparison.OrdinalIgnoreCase)) return 0;
        var digits = f[(name.Length + Mid.Length)..^Ext.Length];
        return digits.Length > 0 && digits.All(char.IsAsciiDigit) && int.TryParse(digits, NumberStyles.None, CultureInfo.InvariantCulture, out var n) ? n : 0;
    }
}
