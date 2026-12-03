using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using OpenBike.Core.Sync;

namespace OpenBike.Ble.Windows;

/// <summary>Secrets in one DPAPI (CurrentUser) encrypted JSON blob. A bad file (undecryptable or not JSON) yields an empty store, is renamed
/// *.bad, and sets <see cref="LoadWarning"/>. The constructor throws on an IO or access error, leaving the file untouched.</summary>
public sealed class DpapiSecretStore : ISecretStore
{
    static readonly byte[] Entropy = Encoding.UTF8.GetBytes("OpenBike.secrets.v1");
    readonly string _path;
    readonly object _lock = new();
    readonly Dictionary<string, string> _d;

    public string? LoadWarning { get; private set; }

    public DpapiSecretStore(string path)
    {
        _path = path;
        _d = Load();
    }

    public string? Get(string key) { lock (_lock) return _d.TryGetValue(key, out var v) ? v : null; }

    public void Set(string key, string? value)
    {
        lock (_lock)
        {
            if (value is null) _d.Remove(key); else _d[key] = value;
            Save();
        }
    }

    Dictionary<string, string> Load()
    {
        if (!File.Exists(_path)) return new();
        try
        {
            var plain = ProtectedData.Unprotect(File.ReadAllBytes(_path), Entropy, DataProtectionScope.CurrentUser);
            return JsonSerializer.Deserialize<Dictionary<string, string>>(plain) ?? throw new JsonException("null");
        }
        // Only a file that can't be decrypted or parsed is bad. An IO or access error (locked, antivirus, DPAPI's assembly missing) throws:
        // the file stays as it is, FallbackSecretStore keeps this session in memory, and the next launch reads it again.
        catch (Exception e) when (e is CryptographicException or JsonException)
        {
            var kept = $"Old file kept as {_path}.bad";
            try { File.Move(_path, _path + ".bad", overwrite: true); }
            catch (Exception m) when (m is IOException or UnauthorizedAccessException) { kept = $"It couldn't be moved aside ({m.GetType().Name}) and will be replaced on the next save"; }
            LoadWarning = $"Secrets file unreadable ({e.GetType().Name}); starting empty. {kept}";
            return new();
        }
    }

    void Save()
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(_path))!);
        var blob = ProtectedData.Protect(JsonSerializer.SerializeToUtf8Bytes(_d), Entropy, DataProtectionScope.CurrentUser);
        var tmp = _path + ".tmp";
        File.WriteAllBytes(tmp, blob);
        File.Move(tmp, _path, overwrite: true);
    }
}
