# Krampus | Video quality control

Krampus checks whether a reference film fits a 15-second ad slot. Use the longer workshop film to try a failing example.

## Try it

Send `demo` for the bakery spot, or paste this JSON as one message:

```json
{"brand":"Northstar","product":"Holiday campaigns","goal":"Book a campaign","reference":"Workshop"}
```

## Read the verdict

`result.metrics` reports duration, estimated cuts and opening brightness. `result.duration_ok` is false for `Workshop`. Change the reference to `Holly` for the 15-second comparison. Brand, product and goal are required. Chat supports those two films only.

## In the workshop

For a rendered order, Krampus also checks dimensions, frame rate, video and audio codecs, and compares three opening frames with Frost’s product still. A mismatch sends the opening back to Aurora for revision. This is a visual similarity check, not general object recognition. Chat does not inspect arbitrary uploads or approve campaigns.