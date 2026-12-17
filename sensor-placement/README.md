# Where do you put 19 sensors to watch 1,123 pipes?

`Network optimization · Python, Gurobi · Team project`

![From challenge to answer](flow.svg)

## In plain words

Think of a city's water pipes. When one bursts, water is wasted and streets flood, and the sooner it is found the better. A sensor can spot a burst, but each one is expensive and only senses the pipes near it. This project works out the cheapest way to place sensors so bursts get caught: first the fewest sensors that watch every pipe, then the best spots when there is only money for a few.

## The challenge

A water distribution network has 1,123 pipes, and a burst in any of them needs to be caught. Pressure sensors can go at candidate locations, and each location detects a known set of pipes. Every sensor costs money, and each pipe bursts independently with a probability of 0.1.

Two questions came out of it. First, what is the fewest sensors that guarantees every possible burst is detected? Second, if the budget is fixed at b sensors, where should they go to catch as many bursts as expected?

## The model

```text
maximize    pipes detected
subject to  a pipe counts only if some chosen sensor covers it
            sensors chosen <= budget b        (b = 0 ... 20)
```

## What came out

- 19 sensors detect every pipe.
- 7 sensors already give 100 of 112.3 expected detections, about 89%.
- A greedy heuristic is the benchmark, so the gap to optimal is measured at every budget.

**The pipe network**

![The pipe network](figure1.png)

**Detections against sensor budget**

![Detections against sensor budget](figure2.png)

**Greedy heuristic against the exact optimum**

![Greedy heuristic against the exact optimum](figure3.png)

## Code

[Browse the code](code). Course supplied input data is not included.

[← All projects](../README.md)
