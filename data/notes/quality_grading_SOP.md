# SOP: Produce Quality Grading & Rejection Codes

Applies to all inspection points prior to packing. Every inspected batch is
logged with an `inspected_kg` figure and, if any portion fails grading, a
`rejected_kg` figure and a `rejection_reason` code.

## Rejection reason codes

- **blossom_end_rot** — Dark, sunken patches on fruit end opposite the stem.
  Physiological disorder, not pest/disease. Root cause is almost always
  inconsistent watering or calcium deficiency, not contamination — affected
  fruit is typically still edible but fails export cosmetic grade.
- **size_out_of_spec** — Fruit outside the target size band for its grade.
- **pest_damage** — Visible insect or pest damage.
- **bruising** — Physical damage, usually from handling/transport.
- **color_defect** — Uneven ripening or discoloration.
- **none** — No specific defect code recorded. Most batches lose a small
  residual amount at trim/handling (typically a few percent of batch weight)
  which is logged in `rejected_kg` without a defect code; a batch with
  `none` and a `rejected_kg` of 0 passed in full. All `rejected_kg` counts
  toward a site's rejection rate regardless of reason code.

## Escalation rule

If any site's 7-day rolling rejection rate exceeds 15% of inspected volume,
the SOP requires flagging it to the site agronomist and opening a
maintenance/root-cause review — cosmetic defects at that scale are treated
as a signal of an underlying operational issue (irrigation, pest, equipment),
not random variance.
