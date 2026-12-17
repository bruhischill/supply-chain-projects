# How many fireworks do you order when you only get one shot?

`Inventory under uncertainty · Python · Team project`

![From challenge to answer](flow.svg)

## In plain words

Picture a street vendor who must buy all the newspapers before the day starts. A fireworks shop is in the same spot, because most sales happen in the one week around July 4th. Order too many and boxes are left over. Order too few and sales are lost. This project finds the best order size using the odds of different demand levels, and checks how price, refunds and discounts change the answer.

## The challenge

SparkFire is a seasonal fireworks retailer. It has to decide how many firecracker sets to order before the single July 4th selling week, and demand is uncertain. Unsold boxes can be returned for a partial refund, and the selling price, the refund fraction and promotional discounts are all levers the retailer can pull.

The challenge is how many units to order, and how each lever shifts the right answer.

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
