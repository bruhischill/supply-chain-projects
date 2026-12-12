# Sizing a parcel locker bank when demand keeps changing

`Stochastic optimization · Pyomo, PuLP, CBC · Team project`

![From challenge to answer](flow.svg)

## The challenge

Build too many lockers and they sit empty. Build too few and parcels get rejected. Demand changes by size and by season.

## The model

```text
stage 1   choose permanent towers at minimum cost covering 25th percentile demand per size
stage 2   lease extra modules at minimum cost to absorb spikes above that base
```

## What came out

- Cheapest base build: 14 towers, 172 lockers, $109,800.
- In a 5 year simulation of 65 four week periods, leased modules were needed in 14 of them.

**Which tower types were leased**

![Which tower types were leased](figure1.png)

**Cost per period, with spikes when modules are leased**

![Cost per period, with spikes when modules are leased](figure2.png)

## Code

[Browse the code](code). Course supplied input data is not included.

[← All projects](../README.md)
