# Forecasting food demand with no sales data

`Forecasting · Machine learning · Python`

![From challenge to answer](flow.svg)

## The challenge

Georgia Tech's dining operations had no systematic way to forecast demand, which led to food waste and inefficient use of resources across 6 facilities. In buffet dining nobody rings up a sale, so there is no record of what was eaten. The only signals are the weight of food prepared and the weight left over.

The challenge was to build a forecast anyway, predicting next day consumption for each facility, and to find where the operation could save.

## The model

```text
signal    weight of food prepared and left over
forecast  next day consumption per facility
```

## What came out

- 6 facilities.
- 12% MAPE (average forecast error).
- 14% less food waste, $180K saved.

## Code

This was company proprietary work.

[← All projects](../README.md)
