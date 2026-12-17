# Sizing a parcel locker bank when demand keeps changing

`Stochastic optimization · Pyomo, PuLP, CBC · Team project`

![From challenge to answer](flow.svg)

## In plain words

You know the wall of lockers where you collect a parcel at a store or an apartment building. Someone has to decide how many lockers to install, in which sizes, before they know how many parcels will turn up. Too many and money is wasted on empty boxes. Too few and parcels get turned away. This project decides how much to build permanently and how much to rent only when it gets busy.

## The challenge

EasyNode is designing a smart parcel locker bank with four locker sizes: small, medium, large and extra large. It can build from 6 candidate tower types, modular and fixed storage variants, and each costs a different amount and holds a different mix of sizes.

Build too many lockers and they sit empty. Build too few and parcels get rejected. So the permanent foundation is sized to the 25th percentile of demand for each locker size, and spikes above that are covered by leasing extra towers. The challenge is which foundation to build, and how many towers to lease in a period when demand goes above it, at the lowest total cost.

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
