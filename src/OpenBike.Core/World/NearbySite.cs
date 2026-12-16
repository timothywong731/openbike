namespace OpenBike.Core.World;

public static class NearbySite
{
    static double Smooth(double from, double to, double value)
    {
        var t = Math.Clamp((value - from) / (to - from), 0, 1);
        return t * t * (3 - 2 * t);
    }

    // OSM has four lanes west of 795 m, then drops a lane before the Admiralty approaches divide.
    // Keep this visual-width profile aligned with the authored Palace kerbs in tools/assets/palace.py.
    public static double MallWidth(double rideWidth, double along) =>
        rideWidth + Math.Max(0, 18 - rideWidth) * Smooth(18, 72, along) * (1 - Smooth(795, 870, along));

    public static (float Left, float Right) MallLaneMarks(double along) =>
        ((float)(Smooth(38, 72, along) * (1 - Smooth(827, 870, along))),
         (float)(Smooth(38, 72, along) * (1 - Smooth(785, 819, along))));

    public static bool Replaces(string area, string feature, IReadOnlySet<string> models) => ReplacedBy(area, feature) is { } model && models.Contains(model);

    /// <summary>The hero (heritage.json) that stands in for a network OSM feature, its GLB there or not (Replaces asks that), or null.</summary>
    public static string? ReplacedBy(string area, string feature) => area != "london_p1" ? null : feature switch
    {
        "osm-183994034" => "quadrant-south",
        "osm-289660524" => "quadrant-south",
        "osm-290406000" => "quadrant-piccadilly",
        "osm-210449303" => "quadrant-north",
        "osm-290461919" => "quadrant-air",
        "osm-290461918" => "quadrant-victory",
        "osm-290461913" => "quadrant-victory",
        "osm-289660527" => "quadrant-return",
        "osm-6036811" => "victoria-station",
        "osm-451259201" => "nova-south",
        "osm-686691593" => "ealing-common-station",
        "osm-502767565" => "acton-town-hall",
        "osm-932670052" => "bush-market-station",
        "osm-14131687" => "bush-empire",
        "osm-268111722" => "coronet-theatre",
        "osm-112660659" => "campden-hill-towers",
        "osm-128290566" => "barkers",
        "osm-595814487" => "olympic-studios",
        "osm-56046748" => "st-anne-kew",
        "osm-25911545" => "gunnersbury-mansion",
        "osm-91030899" => "richmond-town-hall",
        "osm-296360192" => "richmond-theatre",
        "osm-64534728" => "pembroke-lodge",
        "osm-61812032" => "hammersmith-library",
        "osm-29204026" => "hammersmith-apollo",
        "osm-107160897" => "victoria-palace",
        "osm-10810446" => "westminster-cathedral",
        "osm-185101970" => "methodist-hall",
        "osm-39811548" => "supreme-court",
        "osm-256497249" => "portcullis-house",
        "osm-78284" => "treasury",
        "osm-78291" => "foreign-office",
        "osm-1879842" => "ten-downing",
        "osm-1105485949" => "cabinet-office",
        "osm-30656117" => "defence-main",
        "osm-31117060" => "new-scotland-yard",
        "osm-140470549" => "banqueting-house",
        "osm-78616" => "old-war-office",
        "osm-33695114" => "mansion-house",
        "osm-384032820" => "st-mary-woolnoth",
        "osm-172088071" => "staple-inn",
        "osm-350425951" => "orchard-house",
        "osm-27922125" => "all-souls",
        "osm-583928480" => "shaftesbury-fountain",
        "osm-17074208" => "admiralty-arch",
        "osm-185548919" => "apsley-gate",
        "osm-41772567" => "marble-arch",
        "osm-24923117" => "wellington-arch",
        "osm-120316250" => "apsley-house",
        "osm-27186032" => "serpentine-south",
        "osm-161783824" or "osm-645526167" => "serpentine-north",
        "osm-1185531228" or "osm-1185531229" or "osm-1185531230" or "osm-1185531231" => "memorial-gates",
        "osm-1387097848" => "national-gallery",
        "osm-20346396" => "canada-house",
        "osm-30734455" => "south-africa-house",
        "osm-179717015" => "grand-buildings",
        "osm-150920358" => "nelson-column",
        "osm-297204228" => "duke-of-york-column",
        "osm-1187551170" => "mall-artillery-memorial",
        "osm-133153176" => "horse-guards",
        "osm-20350084" => "old-admiralty",
        "osm-153661809" => "piccadilly-lights",
        "osm-30734422" => "st-martin-in-the-fields",
        "osm-5983916" => "london-central-mosque",
        // Hyde Park west (M11): the barracks' tower and blocks, the Serpentine Lido, Cumberland Gate Lodge
        "osm-33849701" or "osm-633596100" or "osm-633596101" or "osm-379084043" or "osm-379084044" or "osm-633596102"
            => "hyde-park-barracks",
        "osm-27186053" => "serpentine-lido",
        "osm-186635648" => "cumberland-gate-lodge",
        // The City and the river (tools/assets/city_survey.json): Tower Bridge's river piers, the two towers over them (from 9 m up), the
        // shore towers and the gates mapped over them; the Tower of London's keep, its stair, every curtain-wall part and tower
        // (_city_survey.py's TOWER_* ids) and a sliver of wall mapped apart (193709110)
        "osm-367652791" or "osm-367652787" or "osm-367652741" or "osm-367652746" or "osm-367654912" or "osm-367654296" or "osm-934173812" or
            "osm-934173814" => "tower-bridge",
        "osm-59213567" or "osm-160628252" or "osm-193463786" or "osm-369125627" or "osm-369135025" or "osm-369135026" or "osm-369135027" or
            "osm-369135029" or "osm-369135032" or "osm-369135035" or "osm-369135042" or "osm-369135044" or "osm-369135772" or
            "osm-369135775" or "osm-369139028" or "osm-369139029" or "osm-369139030" or "osm-369139031" or "osm-369139034" or
            "osm-369139035" or "osm-369142725" or "osm-369142726" or "osm-369142727" or "osm-369142729" or "osm-369143068" or
            "osm-369143069" or "osm-369143087" or "osm-369143089" or "osm-369143424" or "osm-369143426" or "osm-369143427" or
            "osm-370865636" or "osm-370868075" or "osm-370868077" or "osm-370868078" or "osm-370868089" or "osm-370868090" or
            "osm-370868091" or "osm-370868092" or "osm-370870740" or "osm-370870742" or "osm-370870743" or "osm-370870746" or
            "osm-370870747" or "osm-925643342" or "osm-933937189" or "osm-933942623" or "osm-933942624" or "osm-936720730" or
            "osm-936720732" or "osm-193709110"
            => "tower-of-london",
        "osm-369161987" => "st-pauls-cathedral",
        "osm-367646970" or "osm-367646971" => "royal-exchange",
        "osm-553472" => "bank-of-england",
        "osm-31110737" => "the-shard",
        // Westminster (the nine routes): the Palace (its relation and the ways of its towers, halls and ranges), the London Eye
        // (wheel, pier and ticket hall), County Hall (relation and main way) and the Abbey. Westminster Bridge has no footprint to replace.
        "osm-1567699" or "osm-123557148" or "osm-367642689" or "osm-367642704" or "osm-367642699" or "osm-367642700" or "osm-5465171"
            or "osm-367642706" or "osm-367642724" => "palace-of-westminster",
        "osm-204068874" or "osm-153273222" or "osm-1133007198" => "london-eye",
        "osm-1789966" or "osm-315860437" => "county-hall",
        "osm-364313092" => "westminster-abbey",   // the church (its cloisters, chapter house and school stay the network's)
        "osm-5986754" => "one-canada-square",
        "osm-5986805" or "osm-183242123" => "eight-canada-square",
        "osm-532616070" => "newfoundland",
        "osm-534219763" => "one-park-drive",
        "osm-140131868" => "one-westferry-circus",
        "osm-1075809998" => "seven-westferry-circus",
        "osm-5987126" => "fifteen-westferry-circus",
        "osm-193611491" => "westferry-house",
        "osm-177143617" => "riverside-plaza",
        "osm-177143629" => "riverside-court",
        "osm-177143632" => "riverside-west",
        "osm-190714755" => "westferry-arcade",
        "osm-194707484" => "westferry-tower",
        "osm-194708418" => "columbus-north",
        "osm-30952429" => "columbus-south",
        "osm-172886760" => "twenty-five-cabot-square",
        "osm-5986986" => "twenty-cabot-square",
        "osm-199358668" => "five-north-colonnade",
        "osm-365201155" => "ten-south-colonnade",
        "osm-172886761" => "cabot-west",
        "osm-193611490" => "yy-london",
        "osm-140138788" => "cabot-place",
        "osm-309188472" => "one-west-india-quay",
        "osm-309188473" => "hertsmere-place",
        "osm-281015404" => "crossrail-place",
        "osm-175512094" => "five-canada-square",
        "osm-5986920" => "fifteen-canada-square",
        "osm-140124689" => "thirty-north-colonnade",
        "osm-26629535" => "canada-place",
        "osm-177143626" => "twenty-canada-square",
        "osm-190714752" => "twenty-five-canada-square",
        "osm-190714750" => "thirty-three-canada-square",
        "osm-195382150" => "wharf-park-pavilion",
        "osm-704927590" => "canada-pavilion",
        "osm-140132570" => "wharf-station-west",
        "osm-140132633" => "wharf-station-east",
        "osm-5986929" => "one-churchill-place",
        "osm-140124688" => "churchill-arcade",
        "osm-31106556" => "five-churchill-place",
        "osm-183373687" => "twenty-churchill-place",
        "osm-183241873" => "twenty-five-churchill-place",
        "osm-183241875" => "ten-upper-bank-street",
        "osm-532616071" => "one-bank-street",
        "osm-672169364" => "twelve-bank-street",
        "osm-140144141" => "twenty-bank-street",
        "osm-31107863" => "bank-street-annex",
        "osm-140144145" => "twenty-five-bank-street",
        "osm-128134877" => "west-wintergarden",
        "osm-140129371" => "forty-bank-street",
        "osm-140129369" => "east-wintergarden",
        "osm-140129374" => "fifty-bank-street",
        "osm-534219765" or "osm-1449335671" => "ten-park-drive",
        "osm-534219764" => "eight-water-street",
        "osm-534219761" => "twenty-water-street",
        "osm-682969897" => "fifteen-water-street",
        "osm-534219762" => "ten-george-street",
        "osm-791658591" => "one-brannan",
        "osm-791658595" => "harbord-square",
        "osm-967277713" => "cartier-circle",
        "osm-365809822" => "landmark-pinnacle",
        "osm-140235065" => "landmark-east",
        "osm-140235072" => "landmark-west",
        "osm-365809829" => "marsh-wall-hotel",
        "osm-499615258" => "wardian-west",
        "osm-499615259" => "wardian-east",
        "osm-362219033" => "hampton-tower",
        "osm-381545886" => "harcourt-tower",
        "osm-373827544" => "the-madison",
        "osm-31832222" => "discovery-dock",
        "osm-489800170" => "salvor",
        "osm-489800173" => "ostro",
        "osm-489800175" => "sirocco",
        "osm-489800176" => "maine",
        "osm-167524201" => "fraser-place",
        "osm-1107719153" => "bank-street-pier",
        "osm-1194233796" => "padium",
        "osm-191573684" => "waterman-building",
        "osm-267319476" => "cascades-tower",
        "osm-37922065" => "sierra-quebec-bravo",
        "osm-352617208" => "jemstock",
        "osm-140235964" => "churchill-link",
        "osm-142296525" => "international-hotel",
        "osm-263787599" => "south-quay-hotel",
        "osm-352617205" => "discovery-west",
        "osm-791658593" => "seven-brannan",
        "osm-791658596" => "frameworks",
        "osm-372860405" => "royal-albert-hall",
        "osm-4806085" => "great-pagoda",
        "osm-4803632" => "palm-house",
        "osm-985173482" => "richmond-gate-lodge",

        // W5 albert-bridge
        "osm-29795" => "v-and-a",
        "osm-237702955" => "cambridge-house",
        "osm-38215816" => "st-lukes-chelsea",
        "osm-185084284" => "royal-artillery-memorial",
        "osm-25739565" => "harrods",
        "osm-851727368" => "brompton-oratory",
        "osm-3848545" => "burlington-house",
        "osm-96128938" => "st-mary-putney",
        "osm-290321029" => "simpsons-piccadilly",
        "osm-38318289" => "the-lanesborough",
        "osm-26706806" => "the-ritz",
        "osm-149173471" => "palace-theatre",
        "osm-32427834" => "chelsea-old-town-hall",
        "osm-369245408" => "london-pavilion",
        "osm-149173469" => "lyric-theatre",
        "osm-149173453" => "apollo-theatre",
        "osm-149173466" => "gielgud-theatre",
        "osm-149173477" => "sondheim-theatre",
        "osm-300351504" => "park-tower-knightsbridge",
        "osm-535163549" => "lombard-wharf",
        "osm-231522322" => "brompton-road-station",
        "osm-211484721" => "fortnum-and-mason",
        "osm-1011414093" => "star-and-garter-putney",

        // W5 barnes
        "osm-462981981" => "st-mary-barnes",
        "osm-13132325" or "osm-13132325-1" => "old-fire-station-hammersmith",
        "osm-976661502" => "hammersmith-police-station",
        "osm-223327756" => "the-grampians",
        "osm-14397528" => "shepherds-bush-pavilion",
        "osm-972442641" => "the-george-hammersmith",
        "osm-1002485821" => "the-swan-hammersmith",
        "osm-574526415" => "sun-inn-barnes",

        // W5 richmond
        "osm-24864723" => "star-and-garter",
        "osm-222578405" => "old-vicarage-school",
        "osm-91030820" => "odeon-richmond",
        "osm-165333328" => "richmond-station",
        "osm-432769894" => "orange-tree",
        "osm-296365927" => "st-john-the-divine",
        "osm-118583562" => "kew-campanile",
        "osm-1086799782" => "kew-bridge-station",

        // W5 albert-hall
        "osm-3159273" => "acton-town-station",
        "osm-285295097" => "chiswick-park-station",
        "osm-175629798" => "old-pack-horse",
        "osm-205748416" => "chiswick-police-station",
        "osm-205748412" => "chiswick-fire-station",
        "osm-1228717961" => "rivercourt-methodist",
        "osm-991442039" => "olympia",
        "osm-110348060" => "st-mary-abbots",
        "osm-34119034" => "derry-and-toms",
        "osm-23734116" => "royal-geographical-society",
        "osm-130376173" => "hyde-park-hotel",

        // W5 ealing-broadway-trafalgar-square
        "osm-89702384" => "christ-the-saviour-ealing",
        "osm-318887955" => "acton-police-station",
        "osm-1067597609" => "acton-hill-church",
        "osm-108646380" => "old-fire-station-acton",
        "osm-26295319" => "acton-supermarket",
        "osm-107288953" => "st-mary-acton",
        "osm-1066503791" => "george-and-dragon-acton",
        "osm-1065872462" => "acton-library",
        "osm-543985620" => "former-dominion-cinema-acton",
        "osm-112603207" => "bush-theatre",
        "osm-790740428" => "royal-crescent",
        "osm-790740430" => "royal-crescent",
        "osm-790740427" => "royal-crescent",
        "osm-790669284" => "royal-crescent-east",
        "osm-790669283" => "royal-crescent-east",
        "osm-790669282" => "royal-crescent-east",

        // W5 task-10 (R1, R2)
        // W5 palace-limehouse (R1)
        "osm-78294" => "norman-shaw-north",
        "osm-297331784" => "cleopatras-needle",
        "osm-107643576" => "st-martin-within-ludgate",
        "osm-155419713" => "st-mary-aldermary",
        "osm-141329939" => "st-margaret-pattens",
        "osm-59213570" => "all-hallows-by-the-tower",
        "osm-54949420" => "tower-hill-memorial",
        "osm-166320158" => "the-black-friar",
        "osm-159590822" => "unilever-house",
        "osm-31116957" => "institution-of-civil-engineers",
        "osm-41981763" => "st-georges-town-hall",
        "osm-192357239" => "st-mary-cable-street",
        "osm-96563206" => "cable-street-studios",

        // W5 palace-tottenham-court-road
        "osm-41117907" or "osm-41117906" => "centre-point",
        "osm-40463234" => "st-giles-in-the-fields",
        "osm-1902531" or "osm-547280182" => "dover-house", // 547280182: the portico roof, mapped in OSM as its own building=roof
        "osm-139940240" => "wyndhams-theatre",
        "osm-183362109" => "garrick-club",
        "osm-31119923" => "gwydyr-house",
        "osm-425013598" => "flying-horse",
        "osm-109555" => "west-strand-pepperpots",
        "osm-183366864" => "dominion-theatre",
        "osm-107056902" => "phoenix-theatre",
        "osm-172645316" or "osm-349340734" => "london-hippodrome",   // ruling R9: 349340734 is the unnamed block under its corner tower
        "osm-140469329" => "trafalgar-theatre",
        "osm-139810507" => "leicester-square-station",
        "osm-1083568906" => "outernet",
        "osm-96237045" => "charing-cross-road-books",

        // W5 task-11 (R3)
        "osm-140328710" => "grosvenor-hotel",
        "osm-742341354" => "victoria-coach-station",
        "osm-174444765" => "st-barnabas-pimlico",
        "osm-111759951" => "national-audit-office",
        "osm-78961" => "royal-mews",
        "osm-147249462" => "the-orange",
        "osm-902224518" => "swan-house",
        "osm-1182683505" => "cabmens-shelter-chelsea",

        // W5 task-12 (R4, R5)
        "osm-1580241909" => "red-lion-and-pineapple",
        "osm-23729672" => "kew-bridge-court",
        "osm-23729643" => "fountain-leisure-centre",
        "osm-840980021" => "our-lady-of-grace-chiswick",
        "osm-4576696" => "chiswick-tower",

        // 1.6.2 southbank
        "osm-123444154" => "bfi-imax",
        "osm-2023676" => "national-theatre",
        "osm-5987419" => "royal-festival-hall",
        "osm-25298098" => "oxo-tower",
        "osm-24642569" => "tate-modern",
        // 1.6.2 chelsea
        "osm-147249460" => "royal-court-theatre",
        "osm-5317958" => "duke-of-yorks-hq",
        "osm-146130119" => "harvey-nichols",
        "osm-41211136" => "st-pauls-knightsbridge",
        "osm-10807065" => "royal-hospital-chelsea",
        // 1.6.2 city
        "osm-4959489" => "30-st-mary-axe",
        "osm-23988892" => "lloyds-building",
        "osm-201247295" => "20-fenchurch-street",
        "osm-539317283" => "guildhall",
        "osm-19248252" => "old-bailey",
        "osm-90244113" => "st-mary-le-bow",
        "osm-143412191" => "no-1-poultry",
        // 1.6.2 kensington
        "osm-24436446" => "natural-history-museum",
        "osm-904705" => "kensington-palace",
        "osm-372965957" or "osm-372965958" or "osm-372965959" or "osm-372965960" or "osm-372965961" => "albert-memorial",   // the podium and the four continent groups
        "osm-27765411" => "science-museum",
        "osm-788526940" => "queens-tower",
        "osm-27765400" => "royal-college-of-music",
        // 1.6.2 borough
        "osm-26183417" => "southwark-cathedral",
        "osm-3374550" => "monument",
        "osm-143415208" => "fishmongers-hall",
        "osm-143415212" => "st-magnus-the-martyr",
        "osm-82770861" => "borough-market",
        "osm-140208745" => "cannon-street-station",
        // 1.6.2 strand
        "osm-372841786" or "osm-60368357" or "osm-372841787" => "somerset-house",
        "osm-95199889" => "savoy-hotel",
        "osm-27038418" => "charing-cross-station",
        "osm-25904239" => "bush-house",
        "osm-147969007" or "osm-147968999" or "osm-147969002" or "osm-147969004"
            or "osm-164438911" or "osm-164438912" or "osm-164438919" or "osm-164438920" => "blackfriars-station",
        "osm-4245075" => "waterloo-station",
        // 1.6.2 westend
        "osm-5022282" => "bt-tower",
        "osm-39814415" => "selfridges",
        "osm-48180840" => "liberty",
        "osm-10811256" => "broadcasting-house",
        "osm-9261429" => "the-langham",
        "osm-65489484" => "london-palladium",
        // 1.6.2 millbank
        "osm-24553580" => "tate-britain",
        "osm-32998733" => "sis-building",
        "osm-24553530" or "osm-111633682" => "millbank-tower",
        "osm-4965216" => "battersea-power-station",
        // 1.6.2 sloane
        "osm-28682626" => "peter-jones",
        "osm-223451081" => "holy-trinity-sloane-street",
        "osm-95437784" => "cadogan-hall",
        // 1.6.3 westmin
        "osm-54486345" => "st-margarets-westminster",
        "osm-219800264" => "apollo-victoria",
        "osm-26706894" => "the-dorchester",
        "osm-80888188" => "st-marylebone-church",
        "osm-110753809" => "riba",
        // 1.6.3 west
        "osm-640554759" => "design-museum",
        "osm-11833610" => "michelin-house",
        "osm-33887712" => "peace-pagoda",
        "osm-6543238" => "hammersmith-town-hall",
        "osm-26748711" => "ealing-town-hall",
        // 1.6.3 stjames
        "osm-545040" => "st-jamess-palace",
        "osm-161800467" => "marlborough-house",
        "osm-157534204" => "reform-club",
        "osm-38446815" => "the-athenaeum",
        "osm-107035569" => "london-coliseum",
        // 1.6.3 tower
        "osm-1020011" => "port-of-london-authority",
        "osm-435775216" => "trinity-house",
        "osm-309413981" => "leadenhall-building",
        "osm-24348883" => "st-george-in-the-east",
        "osm-386041136" => "royal-mint-court",
        // 1.6.3 fleet
        "osm-2335557" => "royal-courts-of-justice",
        "osm-25904232" => "st-clement-danes",
        "osm-25904245" => "st-mary-le-strand",
        "osm-4076420" => "st-brides",
        "osm-32893368" => "daily-express-building",
        // 1.6.3 cityeast
        "osm-3850933" => "st-helens-bishopsgate",
        "osm-1924304" => "custom-house",
        "osm-166431059" => "tower-42",
        "osm-146986837" => "st-bartholomews-gatehouse",
        "osm-145631775" => "old-billingsgate",
        "osm-145477213" => "smithfield-market",
        "osm-33083748" => "one-new-change",
        // 1.6.3 haymarket
        "osm-153661824" => "theatre-royal-haymarket",
        "osm-143641503" => "his-majestys-theatre",
        "osm-96237011" => "st-jamess-piccadilly",
        "osm-128812567" => "royal-institution",
        "osm-59161723" => "national-portrait-gallery",
        // 1.6.3 bankside
        "osm-8877349" => "former-city-hall",
        "osm-952004363" => "guys-tower",
        "osm-27051948" => "hays-galleria",
        "osm-256517866" or "osm-256517865" => "ivory-house",
        "osm-93612990" => "butlers-wharf",
        // 1.6.3 regents
        "osm-1185513871" or "osm-1185513872" or "osm-684622787" => "royal-academy-of-music",
        "osm-684695074" => "planetarium-dome",
        "osm-24168098" => "st-johns-wood-church",
        // 1.6.3 holborn
        "osm-177044" => "british-museum",
        "osm-28416499" => "freemasons-hall",
        "osm-5987602" => "australia-house",
        "osm-115809009" => "kings-building",
        "osm-25904243" => "india-house",
        // 1.6.3 kensw
        "osm-23699364" => "kew-standpipe-tower",
        "osm-85472866" => "chelsea-old-church",
        "osm-38338967" or "osm-778240812" => "st-pauls-hammersmith",
        "osm-35393530" => "holy-trinity-brompton",
        "osm-5547383" => "albert-hall-mansions",
        "osm-115594423" => "leighton-house",
        // 1.6.3 pallmall
        "osm-4266524" => "lancaster-house",
        "osm-54478457" => "clarence-house",
        "osm-4266528" => "carlton-house-terrace-west",
        "osm-38446590" => "institute-of-directors",
        "osm-25445915" or "osm-946492563" or "osm-946492562" => "wellington-barracks",
        "osm-26637290" => "guards-chapel",
        "osm-8244903" => "qeii-centre",
        // 1.6.3 covent
        "osm-5485985" or "osm-369231406" => "whitehall-court",
        "osm-78595" => "shell-mex-house",
        "osm-173544229" => "st-pauls-covent-garden",
        "osm-33721672" => "royal-opera-house",
        "osm-633369346" => "covent-garden-market",
        "osm-81071485" => "theatre-royal-drury-lane",
        // 1.6.4 southbank2
        "osm-46250966" => "shell-centre",
        "osm-28967337" => "sea-containers-house",
        "osm-25913653" => "hayward-gallery",
        "osm-171614694" => "news-building",
        "osm-25913652" => "queen-elizabeth-hall",
        "osm-23486376" => "old-vic",
        "osm-109866484" or "osm-109866481" => "young-vic",
        // 1.6.4 citychurches
        "osm-166436974" or "osm-166437382" => "st-michael-cornhill",
        "osm-104053780" => "st-stephen-walbrook",
        "osm-126469807" => "st-lawrence-jewry",
        "osm-142173262" => "st-dunstan-in-the-east",
        "osm-150335045" => "st-andrew-undershaft",
        "osm-159646583" => "former-midland-bank",
        "osm-356857428" => "st-vedast-foster-lane",
        "osm-145692496" => "st-katharine-cree",
        "osm-107740117" => "st-botolph-aldgate",
        // 1.6.4 west2
        "osm-184057015" => "st-george-wharf-tower",
        "osm-438951124" => "darwin-building",
        "osm-117008110" => "royal-college-of-organists",
        "osm-154306055" => "one-hyde-park",
        // 1.6.4 memwest
        "osm-559265033" => "wellington-statue",
        "osm-2403931" => "bomber-command-memorial",
        // 1.6.4 cityarch
        "osm-100684524" => "temple-bar",
        "osm-1244235520" => "paternoster-square-column",
        "osm-27186037" => "pavilion-of-the-fountains",
        // 1.6.4 bridges-river: the Thames bridges no ride crosses, each standing in for its OSM ways on the river span (their chunk ribbons,
        // footpaths and levels.json footway decks: ChunkStreamer, WorldKit)
        "osm-201619353" or "osm-1070252761" or "osm-119724182" or "osm-1358467398" or "osm-1227359387" or "osm-1409636119"
            or "osm-1417638424" or "osm-378460901" or "osm-683608887" => "lambeth-bridge",
        "osm-749336136" or "osm-742204207" or "osm-742204209" or "osm-742204210" or "osm-1083956949" => "vauxhall-bridge",

        "osm-23017704" or "osm-536788085" or "osm-536788089" => "battersea-bridge",
        "osm-7225371" or "osm-7225360" or "osm-7225364" or "osm-3713268" or "osm-7225356" => "millennium-bridge",
        "osm-739664513" or "osm-739664512" or "osm-739664511" or "osm-1443360236" or "osm-220100006"
            or "osm-292718364" or "osm-292718369" => "putney-bridge",
        "osm-22957506" => "richmond-bridge",
        "osm-2700151" or "osm-290644470" or "osm-290644472" or "osm-1555346830" or "osm-1555346833" => "southwark-bridge",
        "osm-4254123" or "osm-4254120" => "golden-jubilee-bridges",
        // 1.6.4 citycluster
        "osm-717332347" => "22-bishopsgate",
        "osm-96937598" => "heron-tower",
        "osm-150335048" => "willis-building",
        "osm-702815278" or "osm-665615923" or "osm-669101328" => "100-bishopsgate",
        "osm-498820075" => "the-scalpel",
        "osm-1136851840" => "8-bishopsgate",
        // 1.6.4 memcentral
        "osm-572758808" => "guards-crimean-war-memorial",

        "osm-1184091184" => "york-water-gate",
        _ => null
    };

    public static bool TrafalgarPrecinct(double east, double north) =>
        east is >= 529937 and <= 530057 &&
        north >= 180397 + (east - 529937) * .30 && north <= 180497 + (east - 529937) * .30;

    // Horse Guards Parade's gravel: between Horse Guards Road's east kerb and the Horse Guards building's west front (OSM ways 1336792887,
    // 2263981 and 133153176), from the Treasury garden wall to the Admiralty.
    static readonly (double E, double N)[] Parade = [(529950, 180030), (530055, 180038), (530055, 180140), (529930, 180135), (529938, 180080)];

    public static bool HorseGuardsParade(double east, double north)
    {
        if (east < 529925 || east > 530060 || north < 180025 || north > 180145) return false;
        var inside = false;
        for (int i = 0, j = Parade.Length - 1; i < Parade.Length; j = i++)
            if ((Parade[i].N > north) != (Parade[j].N > north)
                && east < Parade[j].E + (Parade[i].E - Parade[j].E) * (north - Parade[j].N) / (Parade[i].N - Parade[j].N))
                inside = !inside;
        return inside;
    }

    public static bool DressEdge(string id, double along, double length) =>
        along >= 12 && along <= length - 12 && RoadGraph.BaseId(id) switch
        {
            "the-mall" or "constitution-hill" => true,
            "marble-arch" or "wellington-arch" or "charing-cross" => true,
            _ => LondonFrontages.IsRoad(id)
        };

    /// <summary><paramref name="along"/> is base-road metres (GraphEdge.BaseOffsetM + the piece's own offset), whatever piece of the road it is on.</summary>
    public static bool PalaceRoadEdge(string id, double along, bool palace) =>
        palace && (RoadGraph.BaseId(id) is var b && (b == "the-mall" && along <= 300 || b == "constitution-hill" && along >= 490));
}
