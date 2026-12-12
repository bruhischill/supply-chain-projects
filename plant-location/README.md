# One plant in Chicago, or a whole network?

`Facility location · Python`

![From challenge to answer](flow.svg)

## The challenge

Serve six US zones with two products. More plants cut shipping cost but add fixed cost.

## The model

```text
try every plant and product configuration
cost = fixed + variable + transport
repeat with transport cost at 0.5x and 2x
```

## What came out

- Designing from scratch (Princeton, Atlanta, Los Angeles) is cheapest.
- Transport cost changes which configuration wins.

![Optimal yearly cost by strategy](chart.svg)

## Code

[Browse the code](code). Course supplied input data is not included.

[← All projects](../README.md)
