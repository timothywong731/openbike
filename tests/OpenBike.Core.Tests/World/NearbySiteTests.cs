using OpenBike.Core.World;
using System.Numerics;

namespace OpenBike.Core.Tests.World;

public class NearbySiteTests
{
    [Theory]
    [InlineData("london_p1", "osm-17074208", "admiralty-arch", true)]
    [InlineData("london_p1", "osm-185548919", "apsley-gate", true)]
    [InlineData("london_p1", "osm-41772567", "marble-arch", true)]
    [InlineData("london_p1", "osm-24923117", "wellington-arch", true)]
    [InlineData("london_p1", "osm-133153176", "horse-guards", true)]
    [InlineData("london_p1", "osm-30734422", "st-martin-in-the-fields", true)]
    [InlineData("london_p1", "osm-5983916", "london-central-mosque", true)]
    [InlineData("london_p1", "osm-1387097848", "national-gallery", true)]
    [InlineData("london_p1", "osm-20346396", "canada-house", true)]
    [InlineData("london_p1", "osm-30734455", "south-africa-house", true)]
    [InlineData("london_p1", "osm-179717015", "grand-buildings", true)]
    [InlineData("london_p1", "osm-1387097848", "trafalgar-square", false)]
    [InlineData("london_p1", "osm-5986754", "one-canada-square", true)]
    [InlineData("london_p1", "osm-5986805", "eight-canada-square", true)]
    [InlineData("london_p1", "osm-532616070", "newfoundland", true)]
    [InlineData("london_p1", "osm-534219763", "one-park-drive", true)]
    [InlineData("london_p1", "osm-372860405", "royal-albert-hall", true)]
    [InlineData("london_p1", "osm-4806085", "great-pagoda", true)]
    [InlineData("london_p1", "osm-4803632", "palm-house", true)]
    [InlineData("london_p1", "osm-985173482", "richmond-gate-lodge", true)]
    [InlineData("london_p1", "osm-33849701", "hyde-park-barracks", true)]   // Hyde Park west (M11): the barracks' tower and blocks
    [InlineData("london_p1", "osm-633596100", "hyde-park-barracks", true)]
    [InlineData("london_p1", "osm-633596101", "hyde-park-barracks", true)]
    [InlineData("london_p1", "osm-379084043", "hyde-park-barracks", true)]
    [InlineData("london_p1", "osm-379084044", "hyde-park-barracks", true)]
    [InlineData("london_p1", "osm-633596102", "hyde-park-barracks", true)]
    [InlineData("london_p1", "osm-27186053", "serpentine-lido", true)]
    [InlineData("london_p1", "osm-186635648", "cumberland-gate-lodge", true)]
    [InlineData("london_p1", "osm-367652787", "tower-bridge", true)]        // the City and the river: Tower Bridge's north pier,
    [InlineData("london_p1", "osm-367652741", "tower-bridge", true)]        // its south tower over the deck (min_height 9)
    [InlineData("london_p1", "osm-934173814", "tower-bridge", true)]        // and the Southern Gate over the south shore tower
    [InlineData("london_p1", "osm-369135772", "tower-of-london", true)]     // the White Tower
    [InlineData("london_p1", "osm-370868090", "tower-of-london", true)]     // a curtain wall
    [InlineData("london_p1", "osm-369161987", "st-pauls-cathedral", true)]
    [InlineData("london_p1", "osm-367646971", "royal-exchange", true)]      // the portico, mapped apart
    [InlineData("london_p1", "osm-553472", "bank-of-england", true)]        // a relation
    [InlineData("london_p1", "osm-31110737", "the-shard", true)]
    [InlineData("london_p1", "osm-369137116", "tower-of-london", false)]    // the New Armouries stand inside the walls, not in the model
    [InlineData("london_p1", "osm-123557148", "palace-of-westminster", true)]   // Elizabeth Tower
    [InlineData("london_p1", "osm-1567699", "palace-of-westminster", true)]
    [InlineData("london_p1", "osm-204068874", "london-eye", true)]
    [InlineData("london_p1", "osm-315860437", "county-hall", true)]
    [InlineData("london_p1", "osm-364313092", "westminster-abbey", true)]
    [InlineData("london_p1", "osm-33849701", "serpentine-lido", false)]
    [InlineData("london_p1", "osm-20350084", "old-admiralty", true)]        // the generic block under the 1.5 model
    [InlineData("london_p1", "osm-153661809", "piccadilly-lights", true)]   // the screen building under the 1.6 model
    [InlineData("london_p1", "osm-24923117", "apsley-gate", false)]
    [InlineData("london_p1", "osm-185548919", "admiralty-arch", false)]
    [InlineData("regents_park", "osm-185548919", "apsley-gate", false)]
    // 1.6.2 southbank
    [InlineData("london_p1", "osm-123444154", "bfi-imax", true)]
    [InlineData("london_p1", "osm-2023676", "national-theatre", true)]
    [InlineData("london_p1", "osm-5987419", "royal-festival-hall", true)]
    [InlineData("london_p1", "osm-25298098", "oxo-tower", true)]
    [InlineData("london_p1", "osm-24642569", "tate-modern", true)]   // one outline: the power station and the Blavatnik Building
    // 1.6.2 chelsea
    [InlineData("london_p1", "osm-147249460", "royal-court-theatre", true)]
    [InlineData("london_p1", "osm-5317958", "duke-of-yorks-hq", true)]
    [InlineData("london_p1", "osm-146130119", "harvey-nichols", true)]
    [InlineData("london_p1", "osm-41211136", "st-pauls-knightsbridge", true)]
    [InlineData("london_p1", "osm-10807065", "royal-hospital-chelsea", true)]
    // 1.6.2 city
    [InlineData("london_p1", "osm-4959489", "30-st-mary-axe", true)]
    [InlineData("london_p1", "osm-23988892", "lloyds-building", true)]
    [InlineData("london_p1", "osm-201247295", "20-fenchurch-street", true)]
    [InlineData("london_p1", "osm-539317283", "guildhall", true)]
    [InlineData("london_p1", "osm-19248252", "old-bailey", true)]
    [InlineData("london_p1", "osm-90244113", "st-mary-le-bow", true)]
    [InlineData("london_p1", "osm-143412191", "no-1-poultry", true)]
    // 1.6.2 kensington
    [InlineData("london_p1", "osm-24436446", "natural-history-museum", true)]
    [InlineData("london_p1", "osm-904705", "kensington-palace", true)]
    [InlineData("london_p1", "osm-372965957", "albert-memorial", true)]
    [InlineData("london_p1", "osm-372965958", "albert-memorial", true)]
    [InlineData("london_p1", "osm-372965959", "albert-memorial", true)]
    [InlineData("london_p1", "osm-372965960", "albert-memorial", true)]
    [InlineData("london_p1", "osm-372965961", "albert-memorial", true)]
    [InlineData("london_p1", "osm-27765411", "science-museum", true)]
    [InlineData("london_p1", "osm-788526940", "queens-tower", true)]
    [InlineData("london_p1", "osm-27765400", "royal-college-of-music", true)]
    // 1.6.2 borough
    [InlineData("london_p1", "osm-26183417", "southwark-cathedral", true)]   // the cathedral under the 1.6.2 model
    [InlineData("london_p1", "osm-3374550", "monument", true)]   // the column's pedestal under the 1.6.2 model
    [InlineData("london_p1", "osm-143415208", "fishmongers-hall", true)]   // the livery hall under the 1.6.2 model
    [InlineData("london_p1", "osm-143415212", "st-magnus-the-martyr", true)]   // the church under the 1.6.2 model
    [InlineData("london_p1", "osm-82770861", "borough-market", true)]   // the market sheds under the 1.6.2 model
    [InlineData("london_p1", "osm-140208745", "cannon-street-station", true)]   // the station under the 1.6.2 model
    // 1.6.2 strand
    [InlineData("london_p1", "osm-372841786", "somerset-house", true)]      // the river range, the terrace and the Strand block
    [InlineData("london_p1", "osm-60368357", "somerset-house", true)]
    [InlineData("london_p1", "osm-372841787", "somerset-house", true)]
    [InlineData("london_p1", "osm-95199889", "savoy-hotel", true)]
    [InlineData("london_p1", "osm-27038418", "charing-cross-station", true)]
    [InlineData("london_p1", "osm-25904239", "bush-house", true)]
    [InlineData("london_p1", "osm-147969007", "blackfriars-station", true)]      // the station and the river piers OSM maps as columns under the deck
    [InlineData("london_p1", "osm-147968999", "blackfriars-station", true)]
    [InlineData("london_p1", "osm-147969002", "blackfriars-station", true)]
    [InlineData("london_p1", "osm-147969004", "blackfriars-station", true)]
    [InlineData("london_p1", "osm-164438911", "blackfriars-station", true)]
    [InlineData("london_p1", "osm-164438912", "blackfriars-station", true)]
    [InlineData("london_p1", "osm-164438919", "blackfriars-station", true)]
    [InlineData("london_p1", "osm-164438920", "blackfriars-station", true)]
    [InlineData("london_p1", "osm-4245075", "waterloo-station", true)]
    // 1.6.2 westend
    [InlineData("london_p1", "osm-5022282", "bt-tower", true)]          // the procedural skyline tower gives way to the model
    [InlineData("london_p1", "osm-39814415", "selfridges", true)]
    [InlineData("london_p1", "osm-48180840", "liberty", true)]
    [InlineData("london_p1", "osm-10811256", "broadcasting-house", true)]
    [InlineData("london_p1", "osm-9261429", "the-langham", true)]
    [InlineData("london_p1", "osm-65489484", "london-palladium", true)]
    // 1.6.2 millbank
    [InlineData("london_p1", "osm-24553580", "tate-britain", true)]
    [InlineData("london_p1", "osm-32998733", "sis-building", true)]
    [InlineData("london_p1", "osm-24553530", "millbank-tower", true)]   // the tower and the podium OSM maps round its foot
    [InlineData("london_p1", "osm-111633682", "millbank-tower", true)]
    [InlineData("london_p1", "osm-4965216", "battersea-power-station", true)]
    // 1.6.2 sloane
    [InlineData("london_p1", "osm-28682626", "peter-jones", true)]
    [InlineData("london_p1", "osm-223451081", "holy-trinity-sloane-street", true)]
    [InlineData("london_p1", "osm-95437784", "cadogan-hall", true)]
    // 1.6.3 westmin
    [InlineData("london_p1", "osm-54486345", "st-margarets-westminster", true)]
    [InlineData("london_p1", "osm-219800264", "apollo-victoria", true)]
    [InlineData("london_p1", "osm-26706894", "the-dorchester", true)]
    [InlineData("london_p1", "osm-80888188", "st-marylebone-church", true)]
    [InlineData("london_p1", "osm-110753809", "riba", true)]
    // 1.6.3 west
    [InlineData("london_p1", "osm-640554759", "design-museum", true)]
    [InlineData("london_p1", "osm-11833610", "michelin-house", true)]
    [InlineData("london_p1", "osm-33887712", "peace-pagoda", true)]
    [InlineData("london_p1", "osm-6543238", "hammersmith-town-hall", true)]
    [InlineData("london_p1", "osm-26748711", "ealing-town-hall", true)]
    // 1.6.3 stjames
    [InlineData("london_p1", "osm-545040", "st-jamess-palace", true)]   // the palace's ranges and courts under the 1.6.3 model
    [InlineData("london_p1", "osm-161800467", "marlborough-house", true)]   // the house under the 1.6.3 model
    [InlineData("london_p1", "osm-157534204", "reform-club", true)]   // the club under the 1.6.3 model
    [InlineData("london_p1", "osm-38446815", "the-athenaeum", true)]   // the club house under the 1.6.3 model
    [InlineData("london_p1", "osm-107035569", "london-coliseum", true)]   // the theatre under the 1.6.3 model
    // 1.6.3 tower
    [InlineData("london_p1", "osm-1020011", "port-of-london-authority", true)]
    [InlineData("london_p1", "osm-435775216", "trinity-house", true)]
    [InlineData("london_p1", "osm-309413981", "leadenhall-building", true)]
    [InlineData("london_p1", "osm-24348883", "st-george-in-the-east", true)]
    [InlineData("london_p1", "osm-386041136", "royal-mint-court", true)]
    // 1.6.3 fleet
    [InlineData("london_p1", "osm-2335557", "royal-courts-of-justice", true)]
    [InlineData("london_p1", "osm-25904232", "st-clement-danes", true)]
    [InlineData("london_p1", "osm-25904245", "st-mary-le-strand", true)]
    [InlineData("london_p1", "osm-4076420", "st-brides", true)]
    [InlineData("london_p1", "osm-32893368", "daily-express-building", true)]
    // 1.6.3 cityeast
    [InlineData("london_p1", "osm-3850933", "st-helens-bishopsgate", true)]
    [InlineData("london_p1", "osm-1924304", "custom-house", true)]
    [InlineData("london_p1", "osm-166431059", "tower-42", true)]
    [InlineData("london_p1", "osm-146986837", "st-bartholomews-gatehouse", true)]
    [InlineData("london_p1", "osm-145631775", "old-billingsgate", true)]
    [InlineData("london_p1", "osm-145477213", "smithfield-market", true)]
    [InlineData("london_p1", "osm-33083748", "one-new-change", true)]
    // 1.6.3 haymarket
    [InlineData("london_p1", "osm-153661824", "theatre-royal-haymarket", true)]
    [InlineData("london_p1", "osm-143641503", "his-majestys-theatre", true)]
    [InlineData("london_p1", "osm-96237011", "st-jamess-piccadilly", true)]
    [InlineData("london_p1", "osm-128812567", "royal-institution", true)]
    [InlineData("london_p1", "osm-59161723", "national-portrait-gallery", true)]
    // 1.6.3 bankside
    [InlineData("london_p1", "osm-8877349", "former-city-hall", true)]   // the building under the 1.6.3 model
    [InlineData("london_p1", "osm-952004363", "guys-tower", true)]   // the Tower Wing under the 1.6.3 model
    [InlineData("london_p1", "osm-27051948", "hays-galleria", true)]   // the wharf and galleria under the 1.6.3 model
    [InlineData("london_p1", "osm-256517866", "ivory-house", true)]   // the warehouse and its arcade under the 1.6.3 model
    [InlineData("london_p1", "osm-256517865", "ivory-house", true)]   // the warehouse and its arcade under the 1.6.3 model
    [InlineData("london_p1", "osm-93612990", "butlers-wharf", true)]   // Butlers Wharf Buildings under the 1.6.3 model
    // 1.6.3 regents
    [InlineData("london_p1", "osm-1185513871", "royal-academy-of-music", true)]
    [InlineData("london_p1", "osm-1185513872", "royal-academy-of-music", true)]
    [InlineData("london_p1", "osm-684622787", "royal-academy-of-music", true)]   // the Duke's Hall wing
    [InlineData("london_p1", "osm-684695074", "planetarium-dome", true)]   // the dome with the museum block on one outline
    [InlineData("london_p1", "osm-24168098", "st-johns-wood-church", true)]
    // 1.6.3 holborn
    [InlineData("london_p1", "osm-177044", "british-museum", true)]
    [InlineData("london_p1", "osm-28416499", "freemasons-hall", true)]
    [InlineData("london_p1", "osm-5987602", "australia-house", true)]
    [InlineData("london_p1", "osm-115809009", "kings-building", true)]
    [InlineData("london_p1", "osm-25904243", "india-house", true)]
    // 1.6.3 kensw
    [InlineData("london_p1", "osm-23699364", "kew-standpipe-tower", true)]
    [InlineData("london_p1", "osm-85472866", "chelsea-old-church", true)]
    [InlineData("london_p1", "osm-38338967", "st-pauls-hammersmith", true)]
    [InlineData("london_p1", "osm-778240812", "st-pauls-hammersmith", true)]
    [InlineData("london_p1", "osm-35393530", "holy-trinity-brompton", true)]
    [InlineData("london_p1", "osm-5547383", "albert-hall-mansions", true)]
    [InlineData("london_p1", "osm-115594423", "leighton-house", true)]
    // 1.6.3 pallmall
    [InlineData("london_p1", "osm-4266524", "lancaster-house", true)]
    [InlineData("london_p1", "osm-54478457", "clarence-house", true)]
    [InlineData("london_p1", "osm-4266528", "carlton-house-terrace-west", true)]
    [InlineData("london_p1", "osm-38446590", "institute-of-directors", true)]
    [InlineData("london_p1", "osm-25445915", "wellington-barracks", true)]
    [InlineData("london_p1", "osm-946492563", "wellington-barracks", true)]
    [InlineData("london_p1", "osm-946492562", "wellington-barracks", true)]
    [InlineData("london_p1", "osm-26637290", "guards-chapel", true)]
    [InlineData("london_p1", "osm-8244903", "qeii-centre", true)]
    // 1.6.3 covent
    [InlineData("london_p1", "osm-5485985", "whitehall-court", true)]   // Whitehall Court and the National Liberal Club under one model
    [InlineData("london_p1", "osm-369231406", "whitehall-court", true)]
    [InlineData("london_p1", "osm-78595", "shell-mex-house", true)]   // the office block under the 1.6.3 model
    [InlineData("london_p1", "osm-173544229", "st-pauls-covent-garden", true)]   // the church under the 1.6.3 model
    [InlineData("london_p1", "osm-33721672", "royal-opera-house", true)]   // the opera house under the 1.6.3 model
    [InlineData("london_p1", "osm-633369346", "covent-garden-market", true)]   // the market hall under the 1.6.3 model
    [InlineData("london_p1", "osm-81071485", "theatre-royal-drury-lane", true)]   // the theatre under the 1.6.3 model
    // 1.6.4 southbank2
    [InlineData("london_p1", "osm-46250966", "shell-centre", true)]   // the office tower under the 1.6.4 model
    [InlineData("london_p1", "osm-28967337", "sea-containers-house", true)]   // the riverside block under the 1.6.4 model
    [InlineData("london_p1", "osm-25913653", "hayward-gallery", true)]   // the gallery under the 1.6.4 model
    [InlineData("london_p1", "osm-171614694", "news-building", true)]   // the office block under the 1.6.4 model
    [InlineData("london_p1", "osm-25913652", "queen-elizabeth-hall", true)]   // the concert halls under the 1.6.4 model
    [InlineData("london_p1", "osm-23486376", "old-vic", true)]   // the theatre under the 1.6.4 model
    [InlineData("london_p1", "osm-109866484", "young-vic", true)]   // the auditorium and, below, the shop, foyer and back range under the 1.6.4 model
    [InlineData("london_p1", "osm-109866481", "young-vic", true)]
    // 1.6.4 citychurches
    [InlineData("london_p1", "osm-166436974", "st-michael-cornhill", true)]
    [InlineData("london_p1", "osm-166437382", "st-michael-cornhill", true)]
    [InlineData("london_p1", "osm-104053780", "st-stephen-walbrook", true)]
    [InlineData("london_p1", "osm-126469807", "st-lawrence-jewry", true)]
    [InlineData("london_p1", "osm-142173262", "st-dunstan-in-the-east", true)]
    [InlineData("london_p1", "osm-150335045", "st-andrew-undershaft", true)]
    [InlineData("london_p1", "osm-159646583", "former-midland-bank", true)]
    [InlineData("london_p1", "osm-356857428", "st-vedast-foster-lane", true)]
    [InlineData("london_p1", "osm-145692496", "st-katharine-cree", true)]
    [InlineData("london_p1", "osm-107740117", "st-botolph-aldgate", true)]
    // 1.6.4 west2
    [InlineData("london_p1", "osm-184057015", "st-george-wharf-tower", true)]   // the tower under the 1.6.4 model
    [InlineData("london_p1", "osm-438951124", "darwin-building", true)]   // the college block under the 1.6.4 model
    [InlineData("london_p1", "osm-117008110", "royal-college-of-organists", true)]   // the former college under the 1.6.4 model
    [InlineData("london_p1", "osm-154306055", "one-hyde-park", true)]   // the four pavilions under the 1.6.4 model
    // 1.6.4 citycluster
    [InlineData("london_p1", "osm-717332347", "22-bishopsgate", true)]   // the tower under the 1.6.4 model
    [InlineData("london_p1", "osm-96937598", "heron-tower", true)]   // the tower under the 1.6.4 model
    [InlineData("london_p1", "osm-150335048", "willis-building", true)]   // the tower under the 1.6.4 model
    [InlineData("london_p1", "osm-702815278", "100-bishopsgate", true)]   // the site, tower and east wing share one model
    [InlineData("london_p1", "osm-665615923", "100-bishopsgate", true)]
    [InlineData("london_p1", "osm-669101328", "100-bishopsgate", true)]
    [InlineData("london_p1", "osm-498820075", "the-scalpel", true)]   // the tower under the 1.6.4 model
    [InlineData("london_p1", "osm-1136851840", "8-bishopsgate", true)]   // the tower under the 1.6.4 model
    // 1.6.4 memcentral
    [InlineData("london_p1", "osm-231879495", "boudica-group", false)]   // an artwork area, not a chunk building: sited, replaces nothing
    [InlineData("london_p1", "osm-297183679", "women-of-world-war-ii", false)]   // on the island, not a chunk building: sited, replaces nothing
    [InlineData("london_p1", "osm-572758808", "guards-crimean-war-memorial", true)]   // the memorial's outline under the 1.6.4 model
    [InlineData("london_p1", "osm-n25507033", "raf-memorial", false)]   // an OSM node: sited, replaces nothing
    [InlineData("london_p1", "osm-n25507034", "battle-of-britain-monument", false)]   // an OSM node: sited, replaces nothing
    [InlineData("london_p1", "osm-n10969212579", "eleanor-cross", false)]   // an OSM node in the station forecourt: sited, replaces nothing
    [InlineData("london_p1", "osm-267214563", "charles-i-statue", false)]   // the pedestal on its island, not a chunk building: sited, replaces nothing
    [InlineData("london_p1", "osm-1184091184", "york-water-gate", true)]   // the gate's outline under the 1.6.4 model
    [InlineData("london_p1", "osm-n347142989", "churchill-statue", false)]   // an OSM node: sited, replaces nothing
    [InlineData("london_p1", "osm-n1928917133", "gladstone-memorial", false)]   // an OSM node: sited, replaces nothing
    // 1.6.4 memwest
    [InlineData("london_p1", "osm-559265033", "wellington-statue", true)]   // the dais under the 1.6.4 model
    [InlineData("london_p1", "osm-2403931", "bomber-command-memorial", true)]   // the OSM outline under the 1.6.4 model
    // 1.6.4 cityarch
    [InlineData("london_p1", "osm-100684524", "temple-bar", true)]
    [InlineData("london_p1", "osm-1244235520", "paternoster-square-column", true)]   // the column's octagonal base
    [InlineData("london_p1", "osm-27186037", "pavilion-of-the-fountains", true)]
    // 1.6.4 bridges-river: the river span's ways, left out (ribbons, footpaths, levels decks) only when the bridge's GLB is there
    [InlineData("london_p1", "osm-201619353", "lambeth-bridge", true)]
    [InlineData("london_p1", "osm-1070252761", "lambeth-bridge", true)]
    [InlineData("london_p1", "osm-119724182", "lambeth-bridge", true)]
    [InlineData("london_p1", "osm-1358467398", "lambeth-bridge", true)]
    [InlineData("london_p1", "osm-1227359387", "lambeth-bridge", true)]
    [InlineData("london_p1", "osm-1409636119", "lambeth-bridge", true)]
    [InlineData("london_p1", "osm-1417638424", "lambeth-bridge", true)]
    [InlineData("london_p1", "osm-378460901", "lambeth-bridge", true)]
    [InlineData("london_p1", "osm-683608887", "lambeth-bridge", true)]
    [InlineData("london_p1", "osm-749336136", "vauxhall-bridge", true)]
    [InlineData("london_p1", "osm-742204207", "vauxhall-bridge", true)]
    [InlineData("london_p1", "osm-742204209", "vauxhall-bridge", true)]
    [InlineData("london_p1", "osm-742204210", "vauxhall-bridge", true)]
    [InlineData("london_p1", "osm-1083956949", "vauxhall-bridge", true)]
    [InlineData("london_p1", "osm-23017704", "battersea-bridge", true)]
    [InlineData("london_p1", "osm-536788085", "battersea-bridge", true)]
    [InlineData("london_p1", "osm-536788089", "battersea-bridge", true)]
    [InlineData("london_p1", "osm-7225371", "millennium-bridge", true)]
    [InlineData("london_p1", "osm-7225360", "millennium-bridge", true)]
    [InlineData("london_p1", "osm-7225364", "millennium-bridge", true)]
    [InlineData("london_p1", "osm-3713268", "millennium-bridge", true)]
    [InlineData("london_p1", "osm-7225356", "millennium-bridge", true)]
    [InlineData("london_p1", "osm-739664513", "putney-bridge", true)]
    [InlineData("london_p1", "osm-739664512", "putney-bridge", true)]
    [InlineData("london_p1", "osm-739664511", "putney-bridge", true)]
    [InlineData("london_p1", "osm-1443360236", "putney-bridge", true)]
    [InlineData("london_p1", "osm-220100006", "putney-bridge", true)]
    [InlineData("london_p1", "osm-292718364", "putney-bridge", true)]
    [InlineData("london_p1", "osm-292718369", "putney-bridge", true)]
    [InlineData("london_p1", "osm-22957506", "richmond-bridge", true)]
    [InlineData("london_p1", "osm-2700151", "southwark-bridge", true)]
    [InlineData("london_p1", "osm-290644470", "southwark-bridge", true)]
    [InlineData("london_p1", "osm-290644472", "southwark-bridge", true)]
    [InlineData("london_p1", "osm-1555346830", "southwark-bridge", true)]
    [InlineData("london_p1", "osm-1555346833", "southwark-bridge", true)]
    [InlineData("london_p1", "osm-4254123", "golden-jubilee-bridges", true)]
    [InlineData("london_p1", "osm-4254120", "golden-jubilee-bridges", true)]
    public void ReplacementsRequireTheMatchingAsset(string area, string feature, string model, bool replace)
    {
        Assert.Equal(replace, NearbySite.Replaces(area, feature, new HashSet<string> { model }));
        Assert.False(NearbySite.Replaces(area, feature, new HashSet<string>()));
        if (replace) Assert.Equal(model, NearbySite.ReplacedBy(area, feature));   // the hero's name, its GLB there or not
    }

    [Fact]
    public void ReplacedBy_OnlyTheNetworksMappedFeatures()
    {
        Assert.Equal("south-africa-house", NearbySite.ReplacedBy("london_p1", "osm-30734455"));
        Assert.Null(NearbySite.ReplacedBy("regents_park", "osm-30734455"));
        Assert.Null(NearbySite.ReplacedBy("london_p1", "osm-1"));
    }

    [Fact]
    public void HorseGuardsParadeIsTheGroundBetweenTheRoadAndTheBuilding()
    {
        Assert.True(NearbySite.HorseGuardsParade(530000, 180090));
        Assert.False(NearbySite.HorseGuardsParade(529935, 180040));   // Horse Guards Road
        Assert.False(NearbySite.HorseGuardsParade(530080, 180090));   // the Horse Guards building
        Assert.False(NearbySite.HorseGuardsParade(530000, 180200));
    }

    [Fact]
    public void CorridorDressingLeavesTheAlreadyAuthoredPalaceKerbsAndAllJunctionEndsToTheirOwners()
    {
        Assert.False(NearbySite.DressEdge("the-mall", 4, 1020));
        Assert.True(NearbySite.DressEdge("the-mall", 700, 1020));
        Assert.False(NearbySite.DressEdge("constitution-hill", 676, 683));
        Assert.True(NearbySite.DressEdge("constitution-hill", 350, 683));
        Assert.True(NearbySite.DressEdge("baker-street", 350, 683));
        Assert.True(NearbySite.PalaceRoadEdge("the-mall", 299, true));
        Assert.False(NearbySite.PalaceRoadEdge("the-mall", 301, true));
        Assert.True(NearbySite.PalaceRoadEdge("constitution-hill", 501, true));
        Assert.False(NearbySite.PalaceRoadEdge("constitution-hill", 501, false));
    }

    [Fact]
    public void TheMallWidensAcrossTheAvenueAndReturnsToThePassageWidth()
    {
        Assert.Equal(9, NearbySite.MallWidth(9, 0));
        Assert.InRange(NearbySite.MallWidth(9, 45), 9.1, 17.9);
        Assert.Equal(18, NearbySite.MallWidth(9, 600));
        Assert.InRange(NearbySite.MallWidth(9, 815), 9.1, 17.9);
        Assert.Equal(9, NearbySite.MallWidth(9, 929));
    }

    [Fact]
    public void VariableRibbonWidthKeepsTheOriginalCentreAndMarkingDistance()
    {
        Vector3[] points = [new(0, 0, 0), new(0, 0.1f, 10), new(0, 0.2f, 20)];
        var original = MeshBuilders.RoadRibbon(points, 9, false);
        var mall = MeshBuilders.RoadRibbon(points, 9, false, widths: [9, 18, 9]);
        Assert.Equal(original.Uvs, mall.Uvs);
        Assert.Equal(original.Indices, mall.Indices);
        Assert.Equal(18, Math.Abs(mall.Positions[6] - mall.Positions[9]));
        Assert.Equal(points[1].X, (mall.Positions[6] + mall.Positions[9]) / 2);
    }
}
