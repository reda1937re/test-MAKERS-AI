# Data Dictionary

All data here is synthetic, generated for this assignment. Dates are
`YYYY-MM-DD`, covering 2026-03-01 through 2026-05-29 (90 days).

## sites.csv
| column | meaning |
|---|---|
| site_id | unique site code |
| name | display name |
| type | `greenhouse`, `farm`, or `packing_station` |
| primary_crop | main crop grown there (blank for the packing station) |

## production_logs.csv
Daily yield per site (one row per site per day).
| column | meaning |
|---|---|
| date | log date |
| site_id | see sites.csv |
| crop | crop harvested |
| yield_kg | harvested weight that day, kg |
| avg_temp_c | average temperature that day |
| avg_humidity_pct | average relative humidity that day |

## quality_inspections.csv
Per-batch inspection records (multiple batches per site per day).
| column | meaning |
|---|---|
| date | inspection date |
| site_id | see sites.csv |
| batch_id | unique batch identifier |
| crop | crop in this batch |
| inspected_kg | total weight inspected |
| rejected_kg | weight failing grading |
| rejection_reason | see `notes/quality_grading_SOP.md` for code definitions |

## shipments.csv
Outbound shipments from the packing station.
| column | meaning |
|---|---|
| shipment_id | unique shipment identifier |
| date | ship date |
| origin_site_id | always PACK-1 in this dataset |
| destination | distributor/retail destination |
| quantity_kg | shipped weight |
| status | `delivered` or `delayed` |
| delay_days | days late (0 if not delayed) |

## notes/
Unstructured documents — agronomist field notes, a maintenance/incident
log, the quality-grading SOP, and a company overview. Read these; some of
what shows up as a trend in the CSVs is only explained here.
