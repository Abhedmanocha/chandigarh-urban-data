# Interactive sector map for Datawrapper

60 numbered sectors, coloured by how much of their main road has a cycle track. Manimajra, Rajindra Park and Khuda Alisher are left out. Rebuild with `scripts/21_datawrapper_map.py`.

1. In Datawrapper, choose **Create new > Map > Choropleth map > Upload map** and pick `chandigarh_sectors.topojson`.
2. In **Add your data**, upload `sector_data.csv`. Match on `sector`, and use `track_pct` as the values.
3. Colours: steps at 25, 50 and 75, from light to dark blue: `#cde2fb`, `#86b6ef`, `#3987e5`, `#184f95`.
4. Turn on tooltips and paste the text below.
5. Publish, copy the **Visualization only** link and paste it on its own line in the Substack draft.

**Title:** How does your sector do?

**Description:** Share of main road with a cycle track, counting each side separately. Tap a sector for its trees, parks and heat.

**Tooltip title:** `{{ name }}`

**Tooltip body:**

```html
<b>Cycle track:</b> {{ track_text }}<br>
<b>Trees:</b> {{ tree_text }}<br>
<b>Mapped park:</b> {{ park_text }}<br>
<b>Park per person (2001 census):</b> {{ park_person_text }}<br>
<b>Summer ground heat:</b> {{ heat_text }}
```

**Notes:** Tracks and parks as mapped in OpenStreetMap; some may be missing. Roads on a border count for both sectors. Trees are 3 m or taller, images mostly 2009 to 2020. Heat is ground surface, not air, at about 11 am, April to June. Not checked on the ground.

**Source:** OpenStreetMap contributors; Meta and WRI; Landsat; Census 2001

**Link to data:** https://github.com/Abhedmanocha/chandigarh-urban-data
