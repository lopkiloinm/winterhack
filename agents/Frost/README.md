# Frost | 3D product staging

Frost plans a snowy product display with space for a headline. Use the preview to check which product and line will appear on the card before making the artwork.

## Try it

Send `demo`, or paste this JSON as one message:

```json
{"brand":"Cedar Works","product":"Handmade ornaments","goal":"Sell holiday gifts","reviews":["Beautiful handmade detail."]}
```

## What comes back

`result.stage` describes the winter set, `result.texture` identifies the featured product, `result.headline` supplies the copy and `result.format` names the 3D export format. Brand, product and goal are required. Reviews are optional.

## From preview to artwork

In Northstar Studio, upload a JPEG or PNG to create a 1280 × 720 still and a self-contained GLB scene with a textured photo card, trees, snow and camera. Aurora uses the still in the ad. The product remains a photograph, not a reconstructed 3D model. Chat returns the specification only.