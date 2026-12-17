# Forecasting food demand with no sales data

`Forecasting · Machine learning · Python`

![From challenge to answer](flow.svg)

## In plain words

In a buffet dining hall the cooks have to guess how much food to make. Too much ends up in the bin, and too little leaves people hungry. With no checkout, nobody knows how much was actually eaten. This project estimates that from the food prepared and the food left over, and uses it to predict tomorrow's demand so kitchens can prepare the right amount.

## The challenge

Georgia Tech's dining operations had no systematic way to forecast demand. Without a forecast, food waste and resource use were hard to control across 6 dining facilities.

The hard part is that buffet dining has no sales data. Nobody rings up a plate, so there is no record of what was actually eaten. The only signals are how much of each dish the kitchen prepared and how much was left over at the end. Consumption has to be worked out from those two weights, and it has to be predicted a day ahead, because that is when the kitchen decides how much to make.

The challenge was to build that forecast anyway, for each dish at each facility, and to prove it was accurate enough that kitchens could trust it.

## The model

```text
signal     weight prepared minus weight left over = what was consumed
forecast   next day consumption per dish and facility
           stochastic forecasting and a multinomial logit model
output     a prepare this much number, shown on live dashboards
```

The forecast runs as an automated Python pipeline (Flask and Pandas) that refreshes real time dashboards for the kitchens.

## The backtest

A forecast is only worth using if it would have worked on days it had not seen. So the model was backtested on past days: for each day it predicted consumption, and that prediction was compared with what was actually consumed.

The average error across those days was **12% MAPE** (mean absolute percentage error).

## What came out

- **14% less food waste on the dishes covered by the forecast.** Those dishes account for about $12M of spend, out of roughly $50M spent on grocery across the dining operation. The 14% is measured on those dishes only, not on everything served.
- 12% average forecast error in the backtest.
- 6 facilities, with live dashboards for the kitchens.
- $180K saved.

## Code

This was company proprietary work.

[← All projects](../README.md)
