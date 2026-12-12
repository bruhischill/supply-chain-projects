# What does shipping in batches really cost in inventory?

`Supply chain flow · Python`

![From challenge to answer](flow.svg)

## The challenge

Full trailers are cheaper to ship, but goods wait to fill them and pile up after they arrive.

## The model

```text
inventory = vertical gap between cumulative supply and demand curves
waiting time = horizontal gap
```

## What came out

- Compared continuous flow, batched trailers and a promotion.

**Continuous flow**

![Continuous flow](figure1.png)

**Batched by trailer**

![Batched by trailer](figure2.png)

**With a promotion**

![With a promotion](figure3.png)

## Code

[Browse the code](code). Course supplied input data is not included.

[← All projects](../README.md)
