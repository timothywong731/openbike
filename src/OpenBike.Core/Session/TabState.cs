namespace OpenBike.Core.Session;

/// <summary>Which tab of a tab bar is open (the start screen's Home / Routes / Workouts / Race, the ride report's tabs). Starts on the first.</summary>
public sealed class TabState {
  readonly string[] _tabs;
  public TabState(params string[] tabs) {
    if (tabs.Length == 0) throw new ArgumentException("A tab bar needs a tab", nameof(tabs));
    _tabs = tabs;
  }

  public IReadOnlyList<string> Tabs => _tabs;
  public int Index { get; private set; }
  public string Current => _tabs[Index];
  /// <summary>The new tab, after a change only.</summary>
  public event Action<string>? Changed;

  /// <summary>Opens <paramref name="tab"/>; false when it was already open (no event).</summary>
  public bool Select(string tab) {
    var i = Array.IndexOf(_tabs, tab);
    if (i < 0) throw new ArgumentException($"No tab '{tab}'", nameof(tab));
    if (i == Index) return false;
    Index = i; Changed?.Invoke(tab);
    return true;
  }

  /// <summary>The next tab, wrapping (Ctrl+Tab).</summary>
  public void Next() => Select(_tabs[(Index + 1) % _tabs.Length]);
  /// <summary>The previous tab, wrapping (Ctrl+Shift+Tab).</summary>
  public void Prev() => Select(_tabs[(Index + _tabs.Length - 1) % _tabs.Length]);
}
