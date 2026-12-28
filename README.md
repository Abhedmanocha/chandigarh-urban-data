# Chandigarh urban data

Work in progress: roads, cycle tracks, sectors, land use and zoning for Chandigarh, built from official documents and open map data.

- `data/raw/` is kept exactly as downloaded. The large PDFs are not committed; `scripts/01_download.py` fetches them again.
- `metadata/manifest.csv` will list the URL, date and SHA-256 of every source file.
- `data/derived/` holds the cleaned tables and map layers.

## Sources and licences

- Sector, ward and city boundaries: [India Geodata](https://github.com/yashveeeeeeer/india-geodata), [CC BY-SA 2.5 India](https://creativecommons.org/licenses/by-sa/2.5/in/).
- Roads, cycleways and land use polygons: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [Open Database Licence 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- Master Plan 2031 and zoning plans: Chandigarh Administration. The PDFs are linked in the manifest, not redistributed here.

Project structure follows the raw-files, manifest and rebuild-script approach used by [skthewimp](https://github.com/skthewimp).
