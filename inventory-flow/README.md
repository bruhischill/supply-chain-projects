# What does shipping in batches really cost in inventory?

`Supply chain flow · Python`

![From challenge to answer](flow.svg)

## In plain words

Shipping goods in full trailers is cheaper per item, but the goods have to wait until a trailer is full, and then they pile up when it arrives. This project shows, with simple pictures, how much stock sits in the pipeline and how long goods wait because of batching, so the hidden cost of full trailers becomes visible.

## The challenge

A distribution center moves 40 pallets a week, and each pallet spends about 3.5 days in the pipeline between supplier and destination. Trailers carry 26 pallets, so shipping in full trailers is cheaper per pallet.

The catch is that goods wait to fill a trailer and then pile up once it arrives. The challenge is to see what that batching really does to the inventory in the pipeline and to the time each pallet waits, compared with a steady continuous flow.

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
