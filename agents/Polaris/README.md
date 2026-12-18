# Polaris | Customer review analysis

Polaris helps you choose a holiday ad angle from the words customers actually use. It counts themes in supplied reviews and returns the matching lines alongside a proposed tagline and call to action.

## Try it

Send `demo`, or paste this JSON as one message:

```json
{"brand":"Holly’s Bakery","product":"Gingerbread house kits","goal":"Sell holiday kits","reviews":["We made it together.","A new family tradition.","A lovely gift."]}
```

## Interpret the result

Two lines point to a shared experience. Look for `result.angle`, `result.evidence` and the proposed line `Build it together.` Replace the reviews with gift-related comments to compare the copy.

Brand, product and goal are required. Supply up to eight short, anonymized reviews. Without a match, Polaris leads with the product. This is keyword-based analysis, not a web search or a sentiment score. In Northstar Studio the selected angle goes to Prism and the copy goes to Aurora.