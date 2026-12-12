# Designing a factory floor for the next 5 years

`Facility design · Python · Team project`

![From challenge to answer](flow.svg)

## The challenge

How many machines, how much storage, and where does each thing go so parts travel as little as possible?

## The model

```text
Functional   group machines by type
Part based   one line for each part
Fractal      repeat small mixed cells

score each on  capacity, material flow (flow x distance), cost
```

## What came out

- Capacity and storage plan for year 1, then an evolution plan through year 5.
- Flow matrices and floor layouts for all three designs.

**Functional layout, year 1**

![Functional layout, year 1](figure1.png)

**Fractal layout**

![Fractal layout](figure2.png)

**Material flow between departments**

![Material flow between departments](figure3.png)

## Code

[Browse the code](code). Course supplied input data is not included.

[← All projects](../README.md)
