using System.Globalization;
using System.Xml;
using System.Xml.Linq;

namespace OpenBike.Core.Workouts;

public static class ZwoParser {
  const int MaxRepeat = 100, MaxSegments = 2000; const double MaxDurationS = 6 * 3600;
  static readonly IReadOnlyList<CoachMessage> NoMessages = [];

  public static Workout Parse(string xml) => Parse(xml, out _);

  public static Workout Parse(string xml, out int skippedElements) {
    XDocument doc;
    // untrusted input: no DTDs, so no entity-expansion bombs
    try { doc = XDocument.Load(XmlReader.Create(new StringReader(xml), new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit })); }
    catch (XmlException e) { throw new FormatException($"Not a valid .zwo file: {e.Message}", e); }

    var root = doc.Root ?? throw new FormatException("Not a valid .zwo file: no root element");
    var sport = Text(root, "sportType");
    if (sport.Length > 0 && !sport.Equals("bike", StringComparison.OrdinalIgnoreCase))
      throw new FormatException($"Not a cycling workout (sportType={sport})");

    var segs = new List<WorkoutSegment>();
    var skipped = 0;
    double t = 0;
    foreach (var e in root.Element("workout")?.Elements() ?? []) {
      var before = segs.Count; var capped = false;
      var cad = Int(e, "Cadence");
      var msgs = Messages(e);
      void Add(double dur, SegmentKind kind, double a, double b, IReadOnlyList<CoachMessage> m) {
        if (!double.IsFinite(a) || !double.IsFinite(b)) return;
        if (segs.Count >= MaxSegments) { capped = true; return; }
        segs.Add(new(t, dur, kind, a, b, TargetUnit.FtpFraction, cad, m));
        t += dur;
      }
      var dur = Num(e, "Duration");
      switch (e.Name.LocalName) {
        case "Warmup" or "Ramp" or "Cooldown" when Ok(dur):
          Add(dur, SegmentKind.Erg, Num(e, "PowerLow"), Num(e, "PowerHigh"), msgs); break;
        case "SteadyState" or "SolidState" when Ok(dur):
          Add(dur, SegmentKind.Erg, Num(e, "Power"), Num(e, "Power"), msgs); break;
        case "FreeRide" or "MaxEffort" when Ok(dur):
          Add(dur, SegmentKind.Free, 0, 0, msgs); break;
        case "IntervalsT":
          var on = Num(e, "OnDuration"); var off = Num(e, "OffDuration");
          if (!Ok(on) || !Ok(off)) break;
          var onP = Pow(e, "OnPower", "PowerOnHigh"); var offP = Pow(e, "OffPower", "PowerOffHigh");
          if (!double.IsFinite(onP) || !double.IsFinite(offP)) break;
          var reps = (int)Math.Clamp(double.IsFinite(Num(e, "Repeat")) ? Num(e, "Repeat") : 1, 1, MaxRepeat);
          for (var i = 0; i < reps; i++) {
            Add(on, SegmentKind.Erg, onP, onP, i == 0 ? msgs : NoMessages);
            Add(off, SegmentKind.Erg, offP, offP, NoMessages);
          }
          break;
      }
      if (segs.Count == before || capped) skipped++;
    }
    skippedElements = skipped;
    if (segs.Count == 0) throw new FormatException("Workout has no usable segments");
    var name = Text(root, "name");
    var cat = Text(root, "category");
    return new(name.Length > 0 ? name : "Untitled workout", Text(root, "description"), segs, Category: cat.Length > 0 ? cat : null);
  }

  static bool Ok(double d) => double.IsFinite(d) && d > 0 && d <= MaxDurationS;

  static string Text(XElement root, string name) => root.Element(name)?.Value.Trim() ?? "";

  static string? Attr(XElement e, string name) =>
    (e.Attributes().FirstOrDefault(a => a.Name.LocalName.Equals(name, StringComparison.OrdinalIgnoreCase)))?.Value;

  // NaN when missing or unparseable; callers treat non-finite as broken
  static double Num(XElement e, string name) =>
    double.TryParse(Attr(e, name), NumberStyles.Float, CultureInfo.InvariantCulture, out var d) ? d : double.NaN;

  static int? Int(XElement e, string name) {
    var d = Num(e, name);
    return double.IsFinite(d) ? (int)Math.Round(d) : null;
  }

  static double Pow(XElement e, string primary, string fallback) {
    var d = Num(e, primary);
    return double.IsFinite(d) ? d : Num(e, fallback);
  }

  static List<CoachMessage> Messages(XElement e) =>
    e.Elements().Where(c => c.Name.LocalName.Equals("textevent", StringComparison.OrdinalIgnoreCase))
      .Select(c => (off: Num(c, "timeoffset"), msg: Attr(c, "message")))
      .Where(m => double.IsFinite(m.off) && !string.IsNullOrWhiteSpace(m.msg))
      .Select(m => new CoachMessage(m.off, m.msg!)).ToList();
}
