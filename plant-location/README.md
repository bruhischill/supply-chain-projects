# One plant in Chicago, or a whole network?

`Facility location · Python`

![From challenge to answer](flow.svg)

## The challenge

CoolWipes has a plant in Chicago and is deciding whether to add production lines in Princeton, Atlanta and Los Angeles. It makes two product lines, wipes and ointment, and each has its own fixed cost, variable cost and capacity. Demand comes from six US zones and has to be met at the lowest total of fixed, variable and transport cost.

More plants cut shipping cost but add fixed cost, so the right answer depends on volume. The network is then tested again under different scenarios to see how the best answer changes.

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
