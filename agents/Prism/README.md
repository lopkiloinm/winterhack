# Prism | Reference film analysis

Prism measures how quickly a reference film cuts and uses that rhythm to propose the opening of a 15-second spot.

## Try it

Send `demo` or paste this JSON as one message:

```json
{"brand":"Alpine Goods","product":"Wool mittens","goal":"Sell winter gifts","reference":"Holly"}
```

## Read the timing

`result.analysis` includes duration, estimated cut timestamps and opening brightness. `result.opening_seconds` is the proposed first shot length. `result.storyboard` pairs the creative angle with the product and call to action. Aurora uses the timing when assembling the spot.

Brand, product and goal are required. Switch `reference` from `Holly` to `Workshop` to compare the bakery ad with the longer workshop film. These are the two supported references; chat does not fetch arbitrary videos. Cut detection uses frame differences, so flashes or fast motion can look like edits.