# Turning half empty trucks into full ones

`Logistics analysis · Python · Consulting project`

![From challenge to answer](flow.svg)

## The challenge

A cold storage logistics provider ships many less than truckload (LTL) loads, and each one pays for a truck that is partly empty. Some of those loads could travel together.

The project took a year of outbound shipments for 5 customers and looked for loads that share a lane, region, receiver and ship date. It measured how much truck capacity went unused, to find which loads fit in one full truckload and how much combining them could save.

## The model

```text
group outbound shipments by lane, region, receiver and ship date
measure unused truck capacity
flag groups that fit one full truckload
```

## What came out

- A year of shipments for 5 customers.

## Code

This was company proprietary work.

[← All projects](../README.md)
