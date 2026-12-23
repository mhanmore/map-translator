# OS-Liberty.json
- water/land/building rendering doesn't seem as simple as we thought. Blackfriar's bridge is a userul check, also Clifton Suspension Bridge. Both areas show mixture of land and water polygons, it looks like OS intends some of the land to render as islands? But some OS rendering of mudflats is working correctly, e.g. off Portishead in the Severn. land/water relationship needs better understanding.
- OS has much richer UK placenames and rural building data, though city buildings are crude polygons and lack height data
- OS water bodies are much more complete - mapped extends for smaller streams where OS only carries a centreline
- OpenStreetMap tiles seem to implement rounder road geometries - OS look more segmented
- footpaths/minor ways don't seem to be picked up - either missing from the OS zoomestack vectors or perhaps not yet mapped in our translation
- OS airports are not reflected, missing both land use polygons and airfield detail
