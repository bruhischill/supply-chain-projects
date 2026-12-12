# Where do you put 19 sensors to watch 1,123 pipes?

`Network optimization · Python, Gurobi · Team project`

![From challenge to answer](flow.svg)

## The challenge

A water network has 1,123 pipes. A burst is only caught if a sensor is close enough, and every sensor costs money.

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
