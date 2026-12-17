# Designing a factory floor for the next 5 years

`Facility design · Python · Team project`

![From challenge to answer](flow.svg)

## In plain words

A factory floor is a puzzle of machines, storage and walkways. Where things sit decides how far parts have to travel, and every extra step costs time and money. This project compares three ways to arrange a new factory and checks which one still works as orders grow over five years.

## The challenge

FeMoaSa is building a new production facility dedicated to one client and has to decide how to organize it. A functional layout groups machines by type, a fractal layout repeats small mixed cells, and a part based layout gives each part its own line. Demand ramps up over a 5 year horizon, with more parts and more process time needed each year, so the layout has to work in year 1 and still make sense in year 5.

The team of six first sized machine capacity and finished goods storage for year 1. Then it built capacity, material flow and cost models for each layout, and followed how each one changes as demand grows from year 2 to year 5.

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
