# Which factories should stay open?

`Network design · MILP · PuLP, CBC`

![From challenge to answer](flow.svg)

## The challenge

After a merger there are too many plants. Closing one saves fixed cost but raises transport and duty.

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
