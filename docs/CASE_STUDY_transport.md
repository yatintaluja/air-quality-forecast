# Case study: regional transport in the Indo-Gangetic plain

A finding about a region, written up as documentation. The shipped model does not use it and does
not depend on it. It is here so the result is reproducible from the same code and data, and so anyone
running the model somewhere else knows what was tried and what it bought.

## The mechanism

In the autumn and winter stubble season, the plain's air is not locally closed. A site's next-day
PM2.5 carries a signal from its neighbours when the prevailing wind puts them upwind. The region-blind
model cannot see this: it has no notion of direction or neighbours.

## What was measured

Feature: the mean previous-day PM2.5 of the other sites in the region, added alongside CAMS. Both
variants run at the shipped weight (0.90) on the same days, so the only difference is the feature.

| region | days | persistence | blind | skill | with neighbour | skill |
| --- | --- | --- | --- | --- | --- | --- |
| North India | 3,473 | 17.49 | 17.15 | +2.0% | 16.99 | +2.9% |
| United States | 16,881 | 2.99 | 2.77 | +7.5% | 2.81 | +6.1% |

Units: ug/m3. Lower is better for every error column here (persistence, blind, with neighbour);
higher is better for both skill columns.

## What it means

1. In the plain the neighbour term is worth about one point of pooled skill, and it does something
   more useful than that at the site level: one site goes from -3.3% (worse than persistence) to
   +1.2%, and the two sites with the largest day-to-day swings each gain about a point.
2. It is not free everywhere. At two other sites in the same region it costs about a point, and in
   the United States it costs 1.4 points of pooled skill across sixteen sites.
3. So the feature is a property of a place, not of the method. A model that carries it cannot be
   pointed at an arbitrary city without knowing whether that city receives transport. That is why it
   lives here as documentation rather than in the shipped model.

## Two related observations from the same work

- **Plains versus hills.** Sites at elevation do not follow the plain's day-to-day swings; elevation
  separates behaviour more cleanly than distance does. A transport term built for the plain does not
  transfer to hill sites.
- **Fire counts are context, not a predictor.** Satellite fire counts in the source belt showed
  essentially no correlation with the next day's concentration at the receiving sites. The dirty days
  in this region were trapped local and regional combustion under a shallow night boundary layer,
  plus secondary particle formation, not fresh smoke arrival.

## Reproducing

```
python3 case_study_transport.py
```

Reads `data/dataset.csv`, prints the per-site comparison above. Output saved in
`case_study_output.txt`.
