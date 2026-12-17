# Which factories should stay open?

`Network design · MILP · PuLP, CBC`

![From challenge to answer](flow.svg)

## In plain words

A phone company makes its phones in several countries. Where each phone is made changes what it costs to build, to ship and to pay in import tax, called duty. This project decides which factories to keep open and which to close, and how much each should ship to each market, so every customer is served at the lowest total cost. It also asks what happens if one factory has to shut down.

## The challenge

A global phone manufacturer runs plants across 7 regions: North America, South America, the EU, non EU Europe, Japan, the rest of Asia and Africa. It sells two product lines, and each plant has its own fixed cost, variable cost and capacity. Shipping a unit from a plant to a market costs a transport rate for that pair of regions, and a cross region shipment also pays import duty on top of fixed, variable and transport cost.

After a merger there are more plants than the network needs. Closing one saves fixed cost but raises transport and duty. The challenge is to meet every market's demand at the lowest landed cost and decide which plants stay open, and then to see what happens when a specific plant is forced to shut down or scale back.

## The model

```text
minimize    fixed + variable + transport + duty
subject to  every region's demand is met
            plant output <= capacity if open
            open / scale back are binary
```

## What came out

- Solved before and after the merger.
- Forced shutdown and scale back cases show what each restriction costs.

## Code

[Browse the code](code). Course supplied input data is not included.

[← All projects](../README.md)
