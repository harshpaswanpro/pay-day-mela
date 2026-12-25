# Data

Made by `mela extract` from *LaDe-D*, the delivery part of [LaDe by Cainiao](https://huggingface.co/datasets/Cainiao-AI/LaDe-D), Apache 2.0. It records parcel deliveries by couriers in Chinese cities in 2022. I used the files for Chongqing and Yantai.

`days.csv.gz` has one row for each rider and working day (59,768 rows).

| Column | Meaning |
|---|---|
| `city`, `rider`, `date` | rider numbers are new, not the published ones |
| `parcels` | parcels delivered that day |
| `km` | straight-line distance from the hub, through every stop and back. Multiply by 1.3 for road distance |
| `hours` | from the first parcel taken that day to the last one delivered |

`rides.json` has three real days for the ride on the page. Stops are in metres from the hub, rounded to 10 m and turned by a fixed angle.

What was left out:

- days with fewer than 5 parcels or under 4 hours
- jumps of more than 30 km between two stops, which are GPS faults
- deliveries with no location
