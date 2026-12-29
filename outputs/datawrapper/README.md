# Interactive sector map for Datawrapper

60 numbered sectors, coloured by tree cover. Manimajra, Rajindra Park and Khuda Alisher are left out. Rebuild with `scripts/21_datawrapper_map.py`.

1. In Datawrapper, choose **Create new > Map > Choropleth map > Upload map** and pick `chandigarh_sectors.topojson`.
2. In **Add your data**, upload `sector_data.csv`. Match on `sector`, and use `tree_pct` as the values.
3. Colours: steps at 15, 25 and 35, from light to dark green: `#d9ecdc`, `#9ccaa5`, `#4f9a63`, `#1c6b35`.
4. Turn on tooltips and paste the text below.
5. Publish, copy the **Visualization only** link and paste it on its own line in the Substack draft.

**Title:** How does your sector do?

**Description:** Share of land under trees. Tap a sector for its parks and heat.

**Tooltip title:** `{{ name }}`

**Tooltip body:**

```html
<b>Trees:</b> {{ tree_text }}<br>
<b>Mapped park:</b> {{ park_text }}<br>
<b>Park per person (2001 census):</b> {{ park_person_text }}<br>
<b>Summer ground heat:</b> {{ heat_text }}
```

**Notes:** Parks as mapped in OpenStreetMap; some may be missing. Trees are 3 m or taller, images mostly 2009 to 2020. Heat is ground surface, not air, at about 11 am, April to June. Not checked on the ground.

Cycle tracks were taken out of this map in December 2026: a spot check found many unmapped paths, so sector shares are not safe to compare.

**Source:** OpenStreetMap contributors; Meta and WRI; Landsat; Census 2001

**Link to data:** https://github.com/Abhedmanocha/chandigarh-urban-data
