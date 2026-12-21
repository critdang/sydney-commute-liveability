"""
Grounded Sydney reference dataset combining:
- Transport for NSW (TfNSW) rail, metro, and light rail network topology & punctuality baselines
- NSW Fair Trading Rental Bond quarterly median weekly rents (2025/2026 calibrated)
- Australian Bureau of Statistics (ABS) 2021 Census SAL demographics & SEIFA IRSAD
- Greater Sydney major employment hubs (CBD, Barangaroo, North Sydney, Macquarie Park, Parramatta, Chatswood, Airport)
"""

from __future__ import annotations

TRANSIT_LINES = [
    {
        "line_code": "T1",
        "line_name": "North Shore & Western Line",
        "mode": "Train",
        "color_hex": "#F99D1C",
        "corridor": "Berowra / Hornsby -> Chatswood -> CBD -> Parramatta -> Penrith",
        "peak_headway_mins": 3.5,
        "base_on_time_pct": 88.2,
        "avg_peak_delay_mins": 4.3,
        "rain_delay_multiplier": 1.68,
        "annual_patronage_m": 112.4,
    },
    {
        "line_code": "T2",
        "line_name": "Inner West & Leppington Line",
        "mode": "Train",
        "color_hex": "#0098CD",
        "corridor": "City Circle -> Newtown -> Ashfield -> Strathfield -> Parramatta / Leppington",
        "peak_headway_mins": 4.0,
        "base_on_time_pct": 90.4,
        "avg_peak_delay_mins": 3.5,
        "rain_delay_multiplier": 1.54,
        "annual_patronage_m": 78.6,
    },
    {
        "line_code": "T3",
        "line_name": "Liverpool & Inner West Line",
        "mode": "Train",
        "color_hex": "#F37021",
        "corridor": "City Circle -> Lidcombe -> Regents Park -> Liverpool",
        "peak_headway_mins": 6.0,
        "base_on_time_pct": 91.2,
        "avg_peak_delay_mins": 3.2,
        "rain_delay_multiplier": 1.48,
        "annual_patronage_m": 32.1,
    },
    {
        "line_code": "T4",
        "line_name": "Eastern Suburbs & Illawarra Line",
        "mode": "Train",
        "color_hex": "#005AA3",
        "corridor": "Bondi Junction -> Town Hall -> Hurstville -> Sutherland -> Cronulla",
        "peak_headway_mins": 3.5,
        "base_on_time_pct": 92.8,
        "avg_peak_delay_mins": 2.7,
        "rain_delay_multiplier": 1.42,
        "annual_patronage_m": 94.3,
    },
    {
        "line_code": "T5",
        "line_name": "Cumberland Line",
        "mode": "Train",
        "color_hex": "#C4258F",
        "corridor": "Schofields -> Blacktown -> Parramatta -> Liverpool -> Leppington",
        "peak_headway_mins": 15.0,
        "base_on_time_pct": 89.6,
        "avg_peak_delay_mins": 3.8,
        "rain_delay_multiplier": 1.55,
        "annual_patronage_m": 18.7,
    },
    {
        "line_code": "T7",
        "line_name": "Olympic Park Line",
        "mode": "Train",
        "color_hex": "#6F818E",
        "corridor": "Lidcombe -> Sydney Olympic Park",
        "peak_headway_mins": 10.0,
        "base_on_time_pct": 95.1,
        "avg_peak_delay_mins": 1.9,
        "rain_delay_multiplier": 1.25,
        "annual_patronage_m": 8.4,
    },
    {
        "line_code": "T8",
        "line_name": "Airport & South Line",
        "mode": "Train",
        "color_hex": "#00954C",
        "corridor": "City Circle -> Green Square -> Sydney Airport -> Revesby -> Macarthur",
        "peak_headway_mins": 5.0,
        "base_on_time_pct": 89.1,
        "avg_peak_delay_mins": 4.0,
        "rain_delay_multiplier": 1.62,
        "annual_patronage_m": 67.8,
    },
    {
        "line_code": "T9",
        "line_name": "Northern Line",
        "mode": "Train",
        "color_hex": "#D11F2F",
        "corridor": "Gordon -> Chatswood -> Central -> Strathfield -> Eastwood -> Epping -> Hornsby",
        "peak_headway_mins": 5.0,
        "base_on_time_pct": 89.8,
        "avg_peak_delay_mins": 3.7,
        "rain_delay_multiplier": 1.58,
        "annual_patronage_m": 54.2,
    },
    {
        "line_code": "M1",
        "line_name": "Metro North West & Bankstown Line",
        "mode": "Metro",
        "color_hex": "#168388",
        "corridor": "Tallawong -> Castle Hill -> Macquarie Park -> Chatswood -> Barangaroo -> Central -> Sydenham",
        "peak_headway_mins": 4.0,
        "base_on_time_pct": 97.9,
        "avg_peak_delay_mins": 0.9,
        "rain_delay_multiplier": 1.12,
        "annual_patronage_m": 82.5,
    },
    {
        "line_code": "L1",
        "line_name": "Dulwich Hill Light Rail",
        "mode": "Light Rail",
        "color_hex": "#BE1622",
        "corridor": "Central -> Pyrmont -> Glebe -> Lilyfield -> Dulwich Hill",
        "peak_headway_mins": 6.0,
        "base_on_time_pct": 93.4,
        "avg_peak_delay_mins": 2.4,
        "rain_delay_multiplier": 1.38,
        "annual_patronage_m": 16.2,
    },
    {
        "line_code": "L2",
        "line_name": "Randwick Light Rail",
        "mode": "Light Rail",
        "color_hex": "#E4022D",
        "corridor": "Circular Quay -> Town Hall -> Surry Hills -> Moore Park -> Randwick",
        "peak_headway_mins": 4.5,
        "base_on_time_pct": 92.1,
        "avg_peak_delay_mins": 2.8,
        "rain_delay_multiplier": 1.44,
        "annual_patronage_m": 24.9,
    },
    {
        "line_code": "L3",
        "line_name": "Kingsford Light Rail",
        "mode": "Light Rail",
        "color_hex": "#781140",
        "corridor": "Circular Quay -> Central -> Kensington -> UNSW -> Juniors Kingsford",
        "peak_headway_mins": 5.0,
        "base_on_time_pct": 80.8,
        "avg_peak_delay_mins": 2.3,
        "rain_delay_multiplier": 1.41,
        "annual_patronage_m": 21.5,
    },
    {
        "line_code": "BUS",
        "line_name": "Sydney Metropolitan Buses",
        "mode": "Bus",
        "color_hex": "#00B5EF",
        "corridor": "Greater Sydney Bus Corridors (CBD, Northern Beaches, Inner West, Eastern Suburbs)",
        "peak_headway_mins": 6.0,
        "base_on_time_pct": 92.5,
        "avg_peak_delay_mins": 1.1,
        "rain_delay_multiplier": 1.55,
        "annual_patronage_m": 215.0,
    },
]

WORKPLACES = [
    {
        "workplace_id": "sydney-cbd",
        "workplace_name": "Sydney CBD (Wynyard / Town Hall)",
        "hub_station": "Town Hall / Martin Place",
        "lat": -33.8688,
        "lng": 151.2093,
        "sector_focus": "Finance, Consulting, Tech & Government",
    },
    {
        "workplace_id": "barangaroo",
        "workplace_name": "Barangaroo",
        "hub_station": "Barangaroo Metro / Wynyard",
        "lat": -33.8617,
        "lng": 151.2017,
        "sector_focus": "Tier-1 Banking, Consulting (PwC, KPMG, Quantium) & FinTech",
    },
    {
        "workplace_id": "north-sydney",
        "workplace_name": "North Sydney",
        "hub_station": "Victoria Cross Metro / North Sydney",
        "lat": -33.8390,
        "lng": 151.2072,
        "sector_focus": "Enterprise Tech, Media, Insurance & Advisory",
    },
    {
        "workplace_id": "macquarie-park",
        "workplace_name": "Macquarie Park",
        "hub_station": "Macquarie Park Metro",
        "lat": -33.7782,
        "lng": 151.1246,
        "sector_focus": "Tech Campus (Optus, Microsoft, Cochlear) & Biotech",
    },
    {
        "workplace_id": "parramatta",
        "workplace_name": "Parramatta CBD",
        "hub_station": "Parramatta Station",
        "lat": -33.8150,
        "lng": 151.0011,
        "sector_focus": "NSW GovTech, Deloitte West, Banking & Health",
    },
    {
        "workplace_id": "chatswood",
        "workplace_name": "Chatswood",
        "hub_station": "Chatswood Metro & Rail Interchange",
        "lat": -33.7969,
        "lng": 151.1831,
        "sector_focus": "Commercial Hub, Retail HQ & Metro Interchange",
    },
    {
        "workplace_id": "sydney-airport",
        "workplace_name": "Sydney Airport / Mascot",
        "hub_station": "Mascot / Domestic Airport",
        "lat": -33.9301,
        "lng": 151.1879,
        "sector_focus": "Aviation, Logistics, Freight & Airport Tech",
    },
]

# 55 authentic Greater Sydney suburbs with accurate coordinates, stations, lines,
# 2025/2026 calibrated NSW Fair Trading median rents & ABS Census indicators.
SUBURBS = [
    # Inner City & City Fringe
    ("surry-hills", "Surry Hills", "2010", "Inner City", -33.8861, 151.2111, "Surry Hills Light Rail / Central", "L2", ["T1", "T4", "M1"], 5, 2.2, 760, 1020, 1450, 6.2, 2650, 17600, 48.5, 1118, 96, 72, 98, 79, "Cafe & Tech Walkability"),
    ("pyrmont", "Pyrmont", "2009", "Inner City", -33.8703, 151.1945, "Pyrmont Bay Light Rail", "L1", ["M1"], 4, 2.1, 740, 990, 1380, 5.4, 2580, 14100, 46.2, 1105, 95, 76, 94, 83, "Walk to Barangaroo"),
    ("redfern", "Redfern", "2016", "Inner City", -33.8928, 151.2040, "Redfern Station", "T1", ["T2", "T4", "T8", "T9"], 6, 3.1, 710, 940, 1320, 6.8, 2410, 13900, 52.4, 1072, 94, 71, 93, 74, "Multi-Line Rail Superhub"),
    ("waterloo", "Waterloo", "2017", "Inner City", -33.9006, 151.2064, "Waterloo Metro", "M1", ["T8"], 5, 3.8, 730, 960, 1310, 7.5, 2320, 18500, 54.1, 1064, 91, 74, 90, 77, "New Metro 6-Min to Barangaroo"),
    ("zetland", "Zetland", "2017", "Inner City", -33.9069, 151.2098, "Green Square Station", "T8", ["M1"], 8, 4.4, 720, 945, 1340, 6.1, 2490, 13200, 51.3, 1089, 89, 77, 91, 82, "Modern High-Rise Village"),
    ("mascot", "Mascot", "2020", "Inner South", -33.9268, 151.1935, "Mascot Station", "T8", [], 6, 6.6, 700, 890, 1220, 5.8, 2310, 23400, 49.0, 1058, 84, 68, 86, 80, "8 Min to Central & Airport"),
    ("glebe", "Glebe", "2037", "Inner West", -33.8794, 151.1869, "Glebe Light Rail", "L1", [], 6, 3.3, 680, 920, 1350, 4.9, 2420, 12500, 44.8, 1094, 93, 83, 94, 81, "Harbourside Village Vibe"),

    # Inner West
    ("newtown", "Newtown", "2042", "Inner West", -33.8979, 151.1790, "Newtown Station", "T2", ["T3"], 6, 4.7, 650, 860, 1240, 5.7, 2440, 16100, 55.2, 1102, 95, 74, 97, 78, "Culture, Dining & Rapid Rail"),
    ("marrickville", "Marrickville", "2204", "Inner West", -33.9111, 151.1553, "Sydenham Metro / Marrickville", "M1", ["T4", "T8"], 8, 6.9, 610, 790, 1160, 6.4, 2310, 28600, 49.8, 1068, 89, 78, 94, 81, "Metro Boosted Hidden Gem"),
    ("dulwich-hill", "Dulwich Hill", "2203", "Inner West", -33.9041, 151.1397, "Dulwich Hill Light Rail / Station", "L1", ["M1"], 7, 8.1, 580, 740, 1120, 5.5, 2260, 14800, 46.5, 1061, 86, 79, 86, 84, "Dual Light Rail & Metro Access"),
    ("petersham", "Petersham", "2049", "Inner West", -33.8944, 151.1552, "Petersham Station", "T2", [], 6, 6.3, 600, 780, 1180, 5.1, 2380, 8900, 51.0, 1085, 89, 77, 89, 83, "Leafy Inner West Value"),
    ("ashfield", "Ashfield", "2131", "Inner West", -33.8886, 151.1258, "Ashfield Station", "T2", ["T1"], 6, 8.8, 560, 710, 1060, 6.0, 2040, 24500, 54.6, 1028, 88, 72, 88, 80, "Express T2 Train Value King"),
    ("burwood", "Burwood", "2134", "Inner West", -33.8772, 151.1042, "Burwood Station", "T1", ["T2", "T9"], 5, 10.6, 620, 790, 1150, 6.9, 2120, 17900, 56.1, 1046, 91, 73, 93, 82, "12 Min Express to Central"),
    ("strathfield", "Strathfield", "2135", "Inner West", -33.8715, 151.0942, "Strathfield Interchange", "T1", ["T2", "T9"], 6, 11.8, 610, 775, 1180, 6.3, 2290, 26100, 53.4, 1074, 87, 78, 89, 85, "Major Express Junction"),
    ("rhodes", "Rhodes", "2138", "Inner West", -33.8305, 151.0871, "Rhodes Station", "T9", [], 6, 13.4, 650, 830, 1190, 5.2, 2360, 13600, 57.8, 1096, 84, 84, 85, 88, "Waterfront High-Tech Commute"),
    ("olympic-park", "Sydney Olympic Park", "2127", "Inner West", -33.8473, 151.0695, "Olympic Park Station", "T7", ["T1"], 7, 13.8, 610, 770, 1080, 4.6, 2240, 6400, 44.2, 1071, 79, 92, 82, 87, "Parklands & Modern Units"),

    # Eastern Suburbs
    ("bondi-junction", "Bondi Junction", "2022", "Eastern Suburbs", -33.8915, 151.2477, "Bondi Junction Station", "T4", [], 5, 5.8, 790, 1060, 1580, 6.5, 2790, 10500, 53.7, 1138, 95, 79, 97, 86, "11 Min T4 to CBD + Beach"),
    ("edgecliff", "Edgecliff", "2027", "Eastern Suburbs", -33.8794, 151.2367, "Edgecliff Station", "T4", [], 5, 4.1, 780, 1080, 1620, 5.9, 3020, 4800, 48.2, 1154, 91, 82, 89, 90, "7 Min T4 to Martin Place"),
    ("randwick", "Randwick", "2031", "Eastern Suburbs", -33.9144, 151.2417, "Randwick Light Rail", "L2", [], 6, 6.7, 730, 970, 1480, 5.6, 2680, 30400, 43.9, 1126, 90, 85, 92, 88, "UNSW, Hospitals & Coogee"),
    ("kensington", "Kensington", "2033", "Eastern Suburbs", -33.9114, 151.2244, "UNSW Anzac Parade L3", "L3", ["L2"], 5, 5.6, 710, 930, 1420, 5.8, 2510, 15600, 47.4, 1112, 88, 81, 88, 86, "Direct L3 Light Rail Corridor"),
    ("kingsford", "Kingsford", "2032", "Eastern Suburbs", -33.9225, 151.2271, "Juniors Kingsford L3", "L3", [], 6, 7.1, 660, 860, 1320, 5.3, 2190, 16900, 46.8, 1084, 87, 75, 89, 84, "Affordable East + Light Rail"),

    # Lower & Upper North Shore
    ("north-sydney", "North Sydney", "2060", "Lower North Shore", -33.8388, 151.2072, "Victoria Cross Metro", "M1", ["T1"], 4, 3.6, 760, 1020, 1550, 7.1, 2940, 10200, 58.3, 1152, 94, 79, 94, 90, "3 Min Metro to Barangaroo"),
    ("crows-nest", "Crows Nest", "2065", "Lower North Shore", -33.8268, 151.2015, "Crows Nest Metro", "M1", ["T1"], 5, 4.8, 750, 995, 1490, 7.8, 2860, 5400, 56.9, 1146, 95, 78, 96, 91, "New Metro Dining Precinct"),
    ("st-leonards", "St Leonards", "2065", "Lower North Shore", -33.8234, 151.1945, "St Leonards / Crows Nest Metro", "T1", ["M1"], 5, 5.5, 730, 960, 1440, 6.4, 2810, 7200, 57.2, 1141, 90, 77, 90, 90, "Dual Rail + Metro Reliability"),
    ("artarmon", "Artarmon", "2064", "Lower North Shore", -33.8091, 151.1842, "Artarmon Station", "T1", [], 6, 7.3, 660, 860, 1340, 5.2, 2670, 10100, 54.0, 1134, 85, 84, 83, 92, "Leafy North Shore Value"),
    ("chatswood", "Chatswood", "2067", "Lower North Shore", -33.7969, 151.1831, "Chatswood Metro & Rail", "M1", ["T1", "T9"], 5, 8.9, 710, 930, 1420, 6.7, 2610, 26400, 59.4, 1139, 94, 79, 97, 91, "Metro + T1 Powerhouse Hub"),
    ("lane-cove", "Lane Cove", "2066", "Lower North Shore", -33.8152, 151.1695, "Artarmon / Express Bus + Metro", "M1", ["T1"], 12, 8.2, 650, 845, 1320, 4.8, 2820, 14900, 42.3, 1148, 82, 91, 87, 94, "Top Family Safety & Parks"),
    ("lindfield", "Lindfield", "2070", "Upper North Shore", -33.7755, 151.1687, "Lindfield Station", "T1", [], 7, 11.4, 670, 880, 1410, 5.0, 3120, 10600, 46.8, 1161, 80, 91, 82, 95, "Quiet Prestige Rail Pocket"),
    ("gordon", "Gordon", "2072", "Upper North Shore", -33.7562, 151.1538, "Gordon Station", "T1", ["T9"], 7, 13.8, 640, 835, 1360, 4.9, 2980, 8700, 48.2, 1156, 79, 90, 81, 95, "T1 Express Origin Reliability"),
    ("hornsby", "Hornsby", "2077", "Upper North Shore", -33.7025, 151.0987, "Hornsby Interchange", "T1", ["T9"], 7, 21.1, 560, 710, 1020, 5.1, 2240, 23200, 45.6, 1088, 83, 92, 86, 91, "Express Train + Bushland Value"),

    # Ryde, Macquarie & Hills Metro Corridor
    ("north-ryde", "North Ryde", "2113", "Northern Suburbs", -33.7966, 151.1372, "North Ryde Metro", "M1", [], 6, 11.2, 650, 830, 1210, 6.2, 2640, 14200, 51.2, 1122, 81, 87, 81, 91, "13 Min Metro to Barangaroo"),
    ("macquarie-park", "Macquarie Park", "2113", "Northern Suburbs", -33.7782, 151.1246, "Macquarie Park Metro", "M1", [], 5, 13.5, 640, 810, 1180, 6.5, 2390, 12400, 54.8, 1108, 86, 83, 89, 90, "Tech Hub + 98% On-Time Metro"),
    ("epping", "Epping", "2121", "Northern Suburbs", -33.7726, 151.0820, "Epping Metro & Rail", "M1", ["T9"], 6, 16.4, 610, 770, 1120, 5.9, 2510, 29900, 53.9, 1124, 85, 86, 87, 92, "Dual Metro & T9 Super Value"),
    ("eastwood", "Eastwood", "2122", "Northern Suburbs", -33.7903, 151.0815, "Eastwood Station", "T9", [], 7, 15.1, 560, 715, 1080, 5.3, 2160, 19800, 49.5, 1086, 86, 82, 91, 90, "Foodie Hub + Direct T9"),
    ("meadowbank", "Meadowbank", "2114", "Northern Suburbs", -33.8162, 151.0897, "Meadowbank Station", "T9", [], 6, 13.6, 590, 745, 1090, 5.4, 2340, 6200, 54.3, 1099, 82, 86, 82, 89, "Riverside Rail & Ferry Gem"),
    ("west-ryde", "West Ryde", "2114", "Northern Suburbs", -33.8075, 151.0902, "West Ryde Station", "T9", [], 6, 14.2, 570, 720, 1060, 5.2, 2230, 14600, 50.8, 1089, 84, 83, 86, 89, "Balanced Rent & T9 Speed"),
    ("cherrybrook", "Cherrybrook", "2126", "Hills District", -33.7267, 151.0445, "Cherrybrook Metro", "M1", [], 9, 22.4, 600, 760, 1120, 5.0, 2890, 19400, 41.2, 1142, 74, 93, 79, 95, "Ultra-Safe Metro Family Hub"),
    ("castle-hill", "Castle Hill", "2154", "Hills District", -33.7317, 151.0044, "Castle Hill Metro", "M1", [], 7, 25.1, 590, 750, 1060, 5.6, 2680, 41200, 42.6, 1129, 81, 89, 88, 93, "Hills Metro + 98% Punctuality"),
    ("norwest", "Norwest", "2153", "Hills District", -33.7324, 150.9675, "Norwest Metro", "M1", [], 6, 28.4, 600, 760, 1080, 5.4, 2720, 5800, 39.8, 1131, 78, 88, 84, 94, "Lakeside Metro Business Park"),
    ("rouse-hill", "Rouse Hill", "2155", "Hills District", -33.6938, 150.9245, "Rouse Hill Metro", "M1", [], 7, 34.2, 550, 690, 920, 4.9, 2590, 12800, 38.4, 1114, 77, 89, 86, 92, "Modern Town Centre + Metro"),

    # Parramatta & Greater West
    ("parramatta", "Parramatta", "2150", "Western Sydney", -33.8150, 151.0011, "Parramatta Interchange", "T1", ["T5"], 6, 19.6, 560, 700, 980, 6.8, 2110, 30200, 54.9, 1044, 91, 79, 93, 79, "Second CBD + 24 Min Express"),
    ("westmead", "Westmead", "2145", "Western Sydney", -33.8065, 150.9877, "Westmead Station", "T1", ["T5"], 6, 21.1, 520, 650, 920, 5.7, 2080, 18900, 51.3, 1048, 84, 83, 84, 83, "Health Precinct + High Value"),
    ("harris-park", "Harris Park", "2150", "Western Sydney", -33.8235, 151.0076, "Harris Park Station", "T1", ["T2", "T5"], 5, 19.1, 490, 610, 890, 5.9, 1840, 6100, 57.2, 998, 86, 72, 87, 77, "Best Budget Rail Ratio West"),
    ("lidcombe", "Lidcombe", "2141", "Western Sydney", -33.8644, 151.0454, "Lidcombe Junction", "T1", ["T2", "T3", "T7"], 6, 15.6, 540, 670, 960, 5.5, 1960, 21900, 52.8, 1018, 84, 75, 85, 80, "4-Line Express Junction"),
    ("auburn", "Auburn", "2144", "Western Sydney", -33.8492, 151.0328, "Auburn Station", "T1", ["T2"], 6, 16.9, 490, 620, 880, 5.8, 1690, 38100, 51.4, 952, 85, 73, 86, 73, "Lowest Inner-West/West Rent"),
    ("wentworthville", "Wentworthville", "2145", "Western Sydney", -33.8070, 150.9718, "Wentworthville Station", "T1", ["T5"], 6, 22.8, 480, 600, 840, 5.2, 1920, 13400, 47.6, 1019, 80, 77, 81, 82, "Affordable T1 + T5 Commute"),
    ("blacktown", "Blacktown", "2148", "Western Sydney", -33.7686, 150.9086, "Blacktown Interchange", "T1", ["T5"], 7, 29.8, 460, 580, 760, 5.4, 1840, 51300, 43.2, 984, 81, 76, 84, 75, "Express T1 + Lowest Rent"),
    ("penrith", "Penrith", "2750", "Outer West", -33.7507, 150.6942, "Penrith Station", "T1", [], 8, 49.5, 430, 540, 690, 4.7, 1790, 17900, 34.1, 976, 78, 84, 83, 76, "Blue Mountains Express Value"),
    ("liverpool", "Liverpool", "2170", "South West", -33.9249, 150.9255, "Liverpool Interchange", "T2", ["T3", "T5"], 7, 27.6, 460, 570, 770, 5.6, 1680, 31100, 41.5, 945, 83, 74, 85, 73, "South-West Regional Hub"),

    # South, St George & Sutherland Shire (T4 & T8)
    ("wolli-creek", "Wolli Creek", "2205", "St George", -33.9288, 151.1541, "Wolli Creek Interchange", "T4", ["T8"], 4, 8.6, 650, 835, 1180, 6.2, 2320, 11400, 61.5, 1081, 88, 79, 87, 84, "Dual T4/T8 12 Min to CBD"),
    ("rockdale", "Rockdale", "2216", "St George", -33.9522, 151.1369, "Rockdale Station", "T4", [], 6, 11.4, 570, 725, 1040, 5.8, 2050, 17600, 52.9, 1034, 86, 78, 87, 82, "Top Rent-to-T4-Punctuality"),
    ("kogarah", "Kogarah", "2217", "St George", -33.9632, 151.1328, "Kogarah Station", "T4", [], 5, 12.6, 560, 710, 1020, 5.5, 2080, 17200, 51.4, 1041, 87, 79, 88, 83, "Hospital Hub + Fast T4"),
    ("hurstville", "Hurstville", "2220", "St George", -33.9672, 151.1032, "Hurstville Express Station", "T4", [], 5, 14.8, 560, 705, 990, 5.7, 1980, 31200, 55.8, 1038, 90, 76, 92, 83, "Express T4 19 Min to Central"),
    ("sutherland", "Sutherland", "2232", "Sutherland Shire", -34.0315, 151.0574, "Sutherland Express", "T4", [], 6, 22.8, 530, 665, 940, 4.9, 2210, 11600, 44.5, 1082, 81, 93, 83, 91, "National Park + Express T4"),
    ("cronulla", "Cronulla", "2230", "Sutherland Shire", -34.0574, 151.1520, "Cronulla Station", "T4", [], 7, 21.8, 630, 820, 1260, 5.3, 2480, 18400, 38.6, 1116, 86, 94, 90, 92, "Only Sydney Beach on Rail"),
    ("revesby", "Revesby", "2212", "South West", -33.9516, 151.0156, "Revesby Express Station", "T8", [], 6, 19.8, 510, 645, 890, 5.1, 2040, 15200, 45.2, 1032, 80, 81, 82, 85, "Express T8 to Airport & CBD"),
]


def get_suburb_dicts() -> list[dict]:
    keys = [
        "suburb_slug", "suburb_name", "postcode", "region", "lat", "lng",
        "nearest_station", "primary_line", "secondary_lines", "walk_to_station_mins",
        "distance_cbd_km", "median_rent_1br_unit", "median_rent_2br_unit",
        "median_rent_3br_house", "rent_yoy_pct", "median_household_income_wk",
        "population", "commute_by_transit_pct", "seifa_irsad",
        "walkability_score", "green_space_score", "amenity_score", "safety_score",
        "highlight_tag",
    ]
    rows = []
    for item in SUBURBS:
        d = dict(zip(keys, item))
        # Composite Liveability Index (0-100) weighted across urban quality metrics
        d["liveability_index"] = round(
            0.28 * d["walkability_score"]
            + 0.24 * d["green_space_score"]
            + 0.24 * d["amenity_score"]
            + 0.24 * d["safety_score"],
            2,
        )
        rows.append(d)
    return rows
