# Buyer Portal master template (Casey, 4 Dec 2026)

Casey: "Can you save these revisions to the master template for buyer portals."
The approved example is **1000 Westwood Dr** (`properties/1000_westwood.json`,
built copy in `reference/buyer_portal_master_2026-12-04/`). Every new Buyer
Portal follows it.

## 1. Four headlines, no hook line (`buyer_portal.feature_headlines`)

Break the listing narrative into **four** headline blocks, shown two by two.
Each has a short descriptive title and 3-4 brief points (joined with a dot on
the page). No one-line `feature_hook` over them. Model (502 MacArthur):

```json
"feature_headlines": [
  {"head": "Remodeled Top to Bottom, 2021&ndash;22",
   "sub": ["Kitchen, baths, flooring and paint", "Quartz counters and an oversized island",
           "Premium stainless appliances", "Furnace 2022, hot water 2023"]},
  {"head": "Owner&rsquo;s Suite with a Sitting Area", "sub": ["..."]},
  {"head": "Finished Lower Level, Two More Bedrooms", "sub": ["..."]},
  {"head": "Ayr Hill Heights, Walk to Church Street", "sub": ["..."]}
]
```

Typical order: the home's standout (levels / remodel), the kitchen or owner's
suite, outdoor living or lower level, then lot + location + schools.

## 2. Features & Updates: two balanced columns (`buyer_portal.features`)

Exactly two groups, like 502 MacArthur:

```json
"features": {
  "Top Features": ["...", "..."],
  "Updates &amp; Improvements": ["New kitchen hardwood flooring (2026)", "..."]
}
```

- About 10 items each, **one line each** (keep items under ~52 characters).
- Updates newest first, the year in brackets at the end.
- The two columns must end level -- no large open space. The builder deals
  groups into two columns weighted by wrapped lines; trim wording until they match.

## 3. Always on every Buyer Portal

- Authenticated Values: Dated, Customary and Premium cards (a Buyer Analysis
  shows only the one value for the home's condition: `condition` dated /
  customary / updated).
- The Lot (parcel polygon; aerial + lot size until the outline is on file).
- Amenities list and the neighborhood locator map.
- Schools with GreatSchools ratings (under 7 are hidden).
- What the Owners Love (`loves`) and the utilities table when a hot sheet gives them.
- Photo gallery; floor plan as the last gallery image when there is one.

`check_portal.py` fails a Buyer Portal with no amenities/map or no lot, and
notes one without four headlines or without the two-column Features & Updates.
