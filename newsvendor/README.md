# How many fireworks do you order when you only get one shot?

`Inventory under uncertainty · Python · Team project`

![From challenge to answer](flow.svg)

## The challenge

The order is placed before the season. Too little loses sales, too much is left on the shelf.

## The model

```text
critical ratio = Cu / (Cu + Co)
Q* = demand quantile at the critical ratio

Cu = cost of ordering one too few, Co = cost of ordering one too many
```

## What came out

- Studied price, refund rate and quantity discounts.
- Added an in season signal that allows a second order.

**Expected profit against order quantity**

![Expected profit against order quantity](figure1.png)

**Effect of the supplier refund**

![Effect of the supplier refund](figure2.png)

## Code

[Browse the code](code). Course supplied input data is not included.

[← All projects](../README.md)
