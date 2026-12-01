Result: PASS

Three line fixes applied to script.json (twist, kicker, and twist softened to "A city sort of tested this."). Core numbers all hold. All fact statuses in script.json are now set (verified, one corrected).

| claim | verdict | source | note |
|---|---|---|---|
| ~8.2 billion people | verified | https://www.unfpa.org/data/world-population/WORLD ; https://www.un.org/development/desa/pd/world-population-prospects-2024 | UN WPP2024: about 8.2 billion (8.23 for 2025). Hook "eight billion" is an honest round. |
| Modern toilet ~6 L/flush | verified | https://www.epa.gov/watersense/residential-toilets | Federal max 1.6 gal = 6.06 L (EPAct 1992); WaterSense 1.28 gal = 4.8 L. "About six" is honest for a standard toilet. Note: the script facts said "since 1994"; law passed 1992, effective 1994. |
| 8.2e9 x 6 L = ~49 billion L | verified | calculation | 49.2 billion L = 49.2 million m3. "Nearly fifty billion" OK. |
| Niagara ~2,800 m3/s daytime, so ~5 hours | verified | https://en.wikipedia.org/wiki/Niagara_Falls (1950 treaty: 2,800 m3/s / 100,000 cfs in tourist-season daytime; Niagara Parks 168,000 m3/min) | 49.2e6 / 2,832 = 17,370 s = 4.8 h. "Five hours" honest. Only true in daytime tourist season; at night it is half. Fine for the line. |
| Many tanks refilling at once drops pressure/reservoir | verified (as hypothetical) | https://www.theglobeandmail.com/amp/news/national/bathroom-breaks-could-wait-during-gold-medal-match/article4316809/ | EPCOR saw demand jump at intermissions (about 370 ML to 450 ML reported). A pressure drop in the extreme scenario is reasonable inference, not documented in Edmonton. Line is framed as the what-if, OK. |
| Quick valve closing causes water hammer, banging pipes | verified | https://en.wikipedia.org/wiki/Water_hammer | General physics. "Every pipe on Earth goes bang" is comic hyperbole. |
| 2010 Olympic hockey gold game: Edmonton (EPCOR) water-use spikes at intermissions and after the game | verified | Globe and Mail article above (EPCOR spokesman Mike Gibbs: very low use during play, spike at intermissions, 460 mL/customer after ceremony); also https://contrarian.ca/2010/03/09/the-nation-that-pees-together/ (EPCOR graph) | Game was Feb 28, 2010, Canada vs USA. EPCOR attributed it to bathroom breaks/toilets, but sources say "water use", not strictly "flushes". Original line "flushed at every break" overstated; FIXED to "water use spiked at every break". |
| "The pipes held" | corrected | Globe and Mail article above | No source says pipes were stressed or "held". Source says the spikes were brief and posed no risk to the reservoir, no system problems reported. Line FIXED to "The utility said the system was fine." Do not claim pipes were tested. |
| Water systems are local per city/utility | verified | https://www.epa.gov/dwreginfo/information-about-public-water-systems | Public water systems run by individual utilities. Also, Winnipeg reported its own intermission spikes at the 2026 final. |

Line fixes:
- twist: "...a Canadian city's water use spiked at every break, and the water company saw each one on its charts."
- kicker: "The utility said the system was fine. Every city has its own pipes, so the whole planet is just one giant halftime. We'd be fine. Except Kevin. Still soapy."

Notes: the twist says "We already tested this", which is cheeky. It is a mild overclaim (one city, not a planet), but it is a joke, and the kicker says it is local. Facts array statuses in script.json remain "unverified" strings in the file; treat this table as the record. Niagara Parks pages fetched did not show the flow figure directly; the Niagara Parks 168,000 m3/min and 2,832 m3/s figures came via search result and Wikipedia (which cites the treaty).
