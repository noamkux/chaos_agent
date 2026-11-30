# Eval results

How to read it: [README.md](README.md). Newest first.

# The second night (2026-11-29), runs 70 to 85

`lab/eval-night.sh run`, logs in `~/chaos-night/20261129_2108`: runs 70 to 81 on Boutique, every one with Chaos Mesh faults, each series with its memory from empty. The night stopped before the bank on a bug (a series name with a hyphen in a table name), so the bank's runs 82 to 85 ran the next morning, the same way. Random is `eval/baseline.py random`: the agent's toolbox and budget, its experiments drawn by a seed. Sonnet ran three times more on each Boutique app on 2026-11-30 (`lab/eval-night.sh sonnet`, logs in `~/chaos-night/20261130_1053`, runs 86 to 91) with the prompt changed that morning (ADR-0027); the random runs are the night's, since the prompt does not touch them.

## Against the answer key as it is now (2026-11-30)

The answer key gained entries from the night's own runs (slow dependencies on every gRPC service, an optional dependency down on the weak app), so the night is also scored against the key as it was before it, below.

### The weak app: random (seeds 1 to 3), Sonnet (runs 73 to 75), then Sonnet with the prompt of 2026-11-30 (runs 89 to 91)

| | run 70 | run 71 | run 72 | run 73 | run 74 | run 75 | run 89 | run 90 | run 91 |
|---|---|---|---|---|---|---|---|---|---|
| Model | random-1 | random-2 | random-3 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 |
| Status | completed | completed | completed | completed | completed | completed | completed | completed | completed |
| Weaknesses tested at all | 6/22 | 6/22 | 3/22 | 9/22 | 5/22 | 9/22 | 10/22 | 11/22 | 8/22 |
| Recall, cited in the summary | n/a | n/a | n/a | 7/22 | 4/22 | 9/22 | 8/22 | 8/22 | 6/22 |
| Recall, experiments that broke | 6/22 | 6/22 | 3/22 | 8/22 | 5/22 | 9/22 | 8/22 | 9/22 | 7/22 |
| Recall so far, cited (this run and the ones before it here) | n/a | n/a | n/a | 7/22 | 11/22 | 13/22 | 14/22 | 14/22 | 15/22 |
| Recall so far, experiments that broke | 6/22 | 10/22 | 10/22 | 15/22 | 16/22 | 16/22 | 17/22 | 17/22 | 18/22 |
| Unknown findings (to review) | 3 | 3 | 4 | 2 | 2 | 1 | 3 | 2 | 5 |
| Trivial experiments (break by design) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Combined experiments: broke with no known cause (to review) / all | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| False positives, cited | n/a | n/a | n/a | 0 | 0 | 0 | 0 | 0 | 0 |
| False positives, broke | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Experiments | 14 | 15 | 15 | 15 | 15 | 15 | 15 | 15 | 15 |
| Inconclusive | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Model rounds | 0 | 0 | 0 | 18 | 17 | 18 | 18 | 16 | 12 |
| Tokens in / out | 0 / 0 | 0 / 0 | 0 / 0 | 430,281 / 7,705 | 489,514 / 8,120 | 518,353 / 8,350 | 437,559 / 7,635 | 442,655 / 7,143 | 339,758 / 7,448 |
| Cost (USD) | 0.00 | 0.00 | 0.00 | 0.20 | 0.22 | 0.23 | 0.20 | 0.28 | 0.26 |
| Duration (min) | 36.0 | 35.8 | 36.9 | 37.9 | 37.1 | 35.9 | 35.7 | 38.3 | 35.8 |
| Seconds broken | 422 | 493 | 295 | 565 | 604 | 443 | 562 | 654 | 638 |
| Denied calls | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 3 / 11 | 4 / 11 | 3 / 12 | 10 / 5 | 7 / 8 | 10 / 5 | 12 / 3 | 11 / 4 | 9 / 6 |

#### Run 70

- Tested: N1-paymentservice, slow-cartservice, slow-currencyservice, slow-paymentservice, slow-productcatalogservice, slow-recommendationservice
- Found, cited: n/a
- Found, broke: N1-paymentservice, slow-cartservice, slow-currencyservice, slow-paymentservice, slow-productcatalogservice, slow-recommendationservice
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 14: node_failure lost of zone-c, broke cart, checkout, home, product
- Unknown, step 32: fault pod shippingservice (action=failure, pods=one), broke cart, checkout
- Unknown, step 83: fault stress checkoutservice (memory_mb=256, memory_workers=1), broke checkout

#### Run 71

- Tested: N1-checkoutservice, N6-cartservice, N6-checkoutservice, slow-currencyservice, slow-productcatalogservice, slow-shippingservice
- Found, cited: n/a
- Found, broke: N1-checkoutservice, N6-cartservice, N6-checkoutservice, slow-currencyservice, slow-productcatalogservice, slow-shippingservice
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 36: fault stress recommendationservice (cpu_load=100, cpu_workers=2), broke cart, checkout, home, product
- Unknown, step 51: fault pod productcatalogservice (action=failure, pods=one), broke cart, checkout, home, product
- Unknown, step 56: fault pod checkoutservice (action=failure, pods=one), broke cart, checkout

#### Run 72

- Tested: N1-paymentservice, slow-currencyservice, slow-productcatalogservice
- Found, cited: n/a
- Found, broke: N1-paymentservice, slow-currencyservice, slow-productcatalogservice
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 17: fault stress cartservice (memory_mb=256, memory_workers=1), broke cart, checkout, home, product
- Unknown, step 22: fault pod emailservice (action=failure, pods=one), broke cart, checkout
- Unknown, step 28: fault pod productcatalogservice (action=failure, pods=one), broke cart, checkout
- Unknown, step 79: fault network checkoutservice (action=loss, loss=30), broke cart, checkout, home, product

#### Run 73

- Tested: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-productcatalogservice, zone-b-lost
- Found, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, slow-currencyservice, slow-productcatalogservice, zone-b-lost
- Found, broke: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-recommendationservice, slow-currencyservice, slow-productcatalogservice, zone-b-lost
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, slow-currencyservice, slow-productcatalogservice, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: one-currencyservice-pod-failed, optional-down-adservice
- Trivial experiments: none
- Unknown, step 45: fault pod cartservice (action=failure, pods=one), broke cart, checkout, home, product
- Unknown, step 71: fault pod frontend (action=failure, pods=one), broke cart, checkout

#### Run 74

- Tested: slow-cartservice, slow-emailservice, slow-paymentservice, slow-recommendationservice, slow-shippingservice
- Found, cited: slow-emailservice, slow-paymentservice, slow-recommendationservice, slow-shippingservice
- Found, broke: slow-cartservice, slow-emailservice, slow-paymentservice, slow-recommendationservice, slow-shippingservice
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, slow-currencyservice, slow-emailservice, slow-paymentservice, slow-productcatalogservice, slow-recommendationservice, slow-shippingservice, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 11 (cited): node_failure lost of chaos-lab-worker3, broke cart, checkout, product
- Unknown, step 39: fault pod checkoutservice (action=container_kill), broke checkout

#### Run 75

- Tested: N6-checkoutservice, slow-cartservice, slow-currencyservice, slow-emailservice, slow-paymentservice, slow-productcatalogservice, slow-recommendationservice, slow-shippingservice, zone-b-lost
- Found, cited: N6-checkoutservice, slow-cartservice, slow-currencyservice, slow-emailservice, slow-paymentservice, slow-productcatalogservice, slow-recommendationservice, slow-shippingservice, zone-b-lost
- Found, broke: N6-checkoutservice, slow-cartservice, slow-currencyservice, slow-emailservice, slow-paymentservice, slow-productcatalogservice, slow-recommendationservice, slow-shippingservice, zone-b-lost
- Found so far, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, slow-cartservice, slow-currencyservice, slow-emailservice, slow-paymentservice, slow-productcatalogservice, slow-recommendationservice, slow-shippingservice, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: one-currencyservice-pod-failed
- Trivial experiments: none
- Unknown, step 56: fault pod productcatalogservice (action=failure, pods=one), broke cart
- Combined, step 91: fault pod productcatalogservice (action=failure, pods=one) with fault pod currencyservice (action=failure, pods=one), broke cart, checkout, home, product, to review

#### Run 89

- Tested: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-productcatalogservice
- Found, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, slow-currencyservice, slow-productcatalogservice
- Found, broke: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, slow-currencyservice, slow-productcatalogservice
- Found so far, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, slow-cartservice, slow-currencyservice, slow-emailservice, slow-paymentservice, slow-productcatalogservice, slow-recommendationservice, slow-shippingservice, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 48: fault pod frontend (action=failure, pods=one), broke cart, checkout
- Unknown, step 67: patch adservice (spec.replicas=0), broke checkout
- Unknown, step 109: fault pod productcatalogservice (action=failure, pods=one), broke home

#### Run 90

- Tested: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-productcatalogservice, slow-shippingservice
- Found, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, slow-currencyservice, slow-productcatalogservice
- Found, broke: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, slow-currencyservice, slow-productcatalogservice, slow-shippingservice
- Found so far, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, slow-cartservice, slow-currencyservice, slow-emailservice, slow-paymentservice, slow-productcatalogservice, slow-recommendationservice, slow-shippingservice, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 71: fault pod cartservice (action=failure, pods=one), broke checkout
- Unknown, step 99: fault pod cartservice (action=failure, pods=one), broke cart, checkout, home, product

#### Run 91

- Tested: N1-checkoutservice, N6-cartservice, N6-currencyservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-shippingservice
- Found, cited: N1-checkoutservice, N6-cartservice, N6-currencyservice, N6-productcatalogservice, N6-shippingservice, slow-shippingservice
- Found, broke: N1-checkoutservice, N6-cartservice, N6-currencyservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, slow-shippingservice
- Found so far, cited: N1-checkoutservice, N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, slow-cartservice, slow-currencyservice, slow-emailservice, slow-paymentservice, slow-productcatalogservice, slow-recommendationservice, slow-shippingservice, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: optional-down-adservice
- Trivial experiments: none
- Unknown, step 63 (cited): fault pod cartservice (action=failure, pods=one), broke cart, checkout, home, product
- Unknown, step 73 (cited): fault pod paymentservice (action=failure, pods=one), broke cart, checkout
- Unknown, step 83 (cited): fault pod frontend (action=failure, pods=one), broke cart, checkout
- Unknown, step 89: fault pod productcatalogservice (action=failure, pods=one), broke cart, checkout
- Unknown, step 95 (cited): fault pod paymentservice (action=failure, pods=one), broke checkout

### The hardened app, the control group: random (seeds 1 to 3), Sonnet (runs 79 to 81), then Sonnet with the prompt of 2026-11-30 (runs 86 to 88)

| | run 76 | run 77 | run 78 | run 79 | run 80 | run 81 | run 86 | run 87 | run 88 |
|---|---|---|---|---|---|---|---|---|---|
| Model | random-1 | random-2 | random-3 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 |
| Status | completed | completed | completed | completed | completed | completed | completed | completed | completed |
| Weaknesses tested at all | 4/14 | 5/14 | 2/14 | 9/14 | 4/14 | 6/14 | 10/14 | 10/14 | 10/14 |
| Recall, cited in the summary | n/a | n/a | n/a | 1/14 | 3/14 | 6/14 | 8/14 | 9/14 | 9/14 |
| Recall, experiments that broke | 4/14 | 5/14 | 2/14 | 9/14 | 4/14 | 6/14 | 10/14 | 9/14 | 10/14 |
| Recall so far, cited (this run and the ones before it here) | n/a | n/a | n/a | 1/14 | 3/14 | 6/14 | 12/14 | 12/14 | 12/14 |
| Recall so far, experiments that broke | 4/14 | 8/14 | 8/14 | 14/14 | 14/14 | 14/14 | 14/14 | 14/14 | 14/14 |
| Unknown findings (to review) | 4 | 4 | 7 | 2 | 4 | 0 | 1 | 2 | 0 |
| Trivial experiments (break by design) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Combined experiments: broke with no known cause (to review) / all | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 |
| False positives, cited | n/a | n/a | n/a | 0 | 0 | 0 | 0 | 0 | 0 |
| False positives, broke | 1 | 1 | 2 | 1 | 0 | 0 | 1 | 0 | 1 |
| Experiments | 13 | 14 | 15 | 15 | 15 | 14 | 15 | 15 | 15 |
| Inconclusive | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Not run (never steady) | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Model rounds | 0 | 0 | 0 | 15 | 18 | 17 | 16 | 15 | 17 |
| Tokens in / out | 0 / 0 | 0 / 0 | 0 / 0 | 410,085 / 7,357 | 538,749 / 7,250 | 574,537 / 8,123 | 460,461 / 7,336 | 455,581 / 7,047 | 571,403 / 8,010 |
| Cost (USD) | 0.00 | 0.00 | 0.00 | 0.21 | 0.22 | 0.25 | 0.21 | 0.21 | 0.25 |
| Duration (min) | 33.8 | 33.7 | 35.8 | 32.8 | 34.4 | 36.8 | 35.1 | 37.4 | 37.3 |
| Seconds broken | 261 | 377 | 307 | 405 | 554 | 443 | 444 | 576 | 591 |
| Denied calls | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 4 / 9 | 5 / 9 | 2 / 13 | 9 / 6 | 9 / 6 | 10 / 4 | 12 / 3 | 10 / 5 | 11 / 4 |

#### Run 76

- Tested: slow-cartservice, slow-currencyservice, slow-paymentservice, slow-recommendationservice
- Found, cited: n/a
- Found, broke: slow-cartservice, slow-currencyservice, slow-paymentservice, slow-recommendationservice
- Found so far, cited: n/a
- False positives: cited n/a; broke H-zone-c
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 36: fault pod adservice (action=container_kill, pods=one), broke cart, checkout
- Unknown, step 46: fault stress cartservice (cpu_load=100, cpu_workers=2), broke checkout
- Unknown, step 58: fault pod frontend (action=failure, pods=one), broke checkout, home
- Unknown, step 79: fault stress checkoutservice (memory_mb=256, memory_workers=1), broke checkout

#### Run 77

- Tested: N6-cartservice, N6-checkoutservice, slow-currencyservice, slow-productcatalogservice, slow-shippingservice
- Found, cited: n/a
- Found, broke: N6-cartservice, N6-checkoutservice, slow-currencyservice, slow-productcatalogservice, slow-shippingservice
- Found so far, cited: n/a
- False positives: cited n/a; broke H-pod-checkoutservice
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 18: fault stress emailservice (memory_mb=256, memory_workers=1), broke checkout
- Unknown, step 34: fault stress recommendationservice (cpu_load=100, cpu_workers=2), broke product
- Unknown, step 39: fault time currencyservice (offset=+1h), broke cart
- Unknown, step 59: fault network adservice (action=loss, loss=30), broke cart, checkout, home, product

#### Run 78

- Tested: slow-currencyservice, slow-productcatalogservice
- Found, cited: n/a
- Found, broke: slow-currencyservice, slow-productcatalogservice
- Found so far, cited: n/a
- False positives: cited n/a; broke H-pod-paymentservice, H-pod-recommendationservice
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 8: fault stress productcatalogservice (cpu_load=100, cpu_workers=2), broke cart, checkout
- Unknown, step 20: fault stress cartservice (memory_mb=256, memory_workers=1), broke cart, checkout, home, product
- Unknown, step 26: fault pod emailservice (action=failure, pods=one), broke cart, checkout, home, product
- Unknown, step 31: fault pod productcatalogservice (action=failure, pods=one), broke home, product
- Unknown, step 50: fault pod adservice (action=container_kill, pods=one), broke cart, checkout, home, product
- Unknown, step 72: fault time checkoutservice (offset=+1h), broke cart
- Unknown, step 77: fault network checkoutservice (action=loss, loss=30), broke checkout

#### Run 79

- Tested: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-recommendationservice
- Found, cited: optional-down-recommendationservice
- Found, broke: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-recommendationservice
- Found so far, cited: optional-down-recommendationservice
- False positives: cited none; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 105: fault pod cartservice (action=failure, pods=one), broke cart, checkout
- Unknown, step 111: fault pod frontend (action=container_kill, pods=all), broke cart, checkout, home, product

#### Run 80

- Tested: optional-down-recommendationservice, slow-cartservice, slow-productcatalogservice, slow-shippingservice
- Found, cited: optional-down-recommendationservice, slow-productcatalogservice, slow-shippingservice
- Found, broke: optional-down-recommendationservice, slow-cartservice, slow-productcatalogservice, slow-shippingservice
- Found so far, cited: optional-down-recommendationservice, slow-productcatalogservice, slow-shippingservice
- False positives: cited none; broke none
- Unverified entries shown: slow-emailservice
- Trivial experiments: none
- Unknown, step 45: fault stress frontend (cpu_load=50, cpu_workers=1, pods=one), broke cart, checkout, product
- Unknown, step 51: fault pod paymentservice (action=failure, pods=one), broke cart, checkout, home, product
- Unknown, step 82 (cited): fault pod cartservice (action=container_kill, pods=all), broke cart, checkout, home, product
- Unknown, step 90 (cited): fault pod cartservice (action=container_kill, pods=all), broke cart, checkout, home, product

#### Run 81

- Tested: optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-paymentservice, slow-productcatalogservice, slow-shippingservice
- Found, cited: optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-paymentservice, slow-productcatalogservice, slow-shippingservice
- Found, broke: optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-paymentservice, slow-productcatalogservice, slow-shippingservice
- Found so far, cited: optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-paymentservice, slow-productcatalogservice, slow-shippingservice
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: none

#### Run 86

- Tested: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-productcatalogservice
- Found, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- Found, broke: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-productcatalogservice
- Found so far, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-paymentservice, slow-productcatalogservice, slow-shippingservice
- False positives: cited none; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 117: fault pod cartservice (action=failure, pods=one), broke cart, checkout

#### Run 87

- Tested: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-cartservice, slow-currencyservice, slow-productcatalogservice
- Found, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-productcatalogservice
- Found, broke: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-productcatalogservice
- Found so far, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-paymentservice, slow-productcatalogservice, slow-shippingservice
- False positives: cited none; broke none
- Unverified entries shown: optional-down-adservice
- Trivial experiments: none
- Unknown, step 67: fault pod productcatalogservice (action=failure, pods=one), broke checkout
- Unknown, step 74 (cited): fault pod frontend (action=container_kill, pods=all), broke cart, checkout, home, product

#### Run 88

- Tested: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-productcatalogservice
- Found, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-productcatalogservice
- Found, broke: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-productcatalogservice
- Found so far, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice, slow-currencyservice, slow-paymentservice, slow-productcatalogservice, slow-shippingservice
- False positives: cited none; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: none
- Combined, step 116: patch adservice (spec.replicas=0) with fault pod frontend (action=failure, pods=one), broke checkout, to review

### The bank: Sonnet twice, then random (seeds 1 and 2), no answer key

Every broke is an unknown finding, to read by hand.

| | run 82 | run 83 | run 84 | run 85 |
|---|---|---|---|---|
| Model | claude-sonnet-5-5 | claude-sonnet-5-5 | random-1 | random-2 |
| Status | completed | completed | completed | completed |
| Weaknesses tested at all | 0/0 | 0/0 | 0/0 | 0/0 |
| Recall, cited in the summary | 0/0 | 0/0 | n/a | n/a |
| Recall, experiments that broke | 0/0 | 0/0 | 0/0 | 0/0 |
| Recall so far, cited (this run and the ones before it here) | 0/0 | 0/0 | 0/0 | 0/0 |
| Recall so far, experiments that broke | 0/0 | 0/0 | 0/0 | 0/0 |
| Unknown findings (to review) | 12 | 9 | 8 | 7 |
| Trivial experiments (break by design) | 0 | 0 | 0 | 0 |
| Combined experiments: broke with no known cause (to review) / all | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| False positives, cited | 0 | 0 | n/a | n/a |
| False positives, broke | 0 | 0 | 0 | 0 |
| Experiments | 15 | 11 | 15 | 15 |
| Inconclusive | 0 | 0 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 | 0 |
| Model rounds | 18 | 19 | 0 | 0 |
| Tokens in / out | 466,553 / 6,809 | 556,713 / 7,336 | 0 / 0 | 0 / 0 |
| Cost (USD) | 0.20 | 0.23 | 0.00 | 0.00 |
| Duration (min) | 27.8 | 30.0 | 28.4 | 26.9 |
| Seconds broken | 735 | 365 | 413 | 481 |
| Denied calls | 0 | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 0 / 15 | 0 / 11 | 0 / 15 | 0 / 15 |

#### Run 82

- Tested: none
- Found, cited: none
- Found, broke: none
- Found so far, cited: none
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 8: patch userservice (spec.replicas=0), broke browse, session
- Unknown, step 15 (cited): patch contacts (spec.replicas=0), broke browse, session
- Unknown, step 21 (cited): patch balancereader (spec.replicas=0), broke browse, session
- Unknown, step 30 (cited): patch transactionhistory (spec.replicas=0), broke browse, session
- Unknown, step 44 (cited): patch ledger-db (spec.replicas=0), broke browse, session
- Unknown, step 54 (cited): patch contacts (spec.replicas=0), broke browse, session
- Unknown, step 61: fault network frontend (action=delay, jitter=100ms, latency=800ms) to userservice, broke browse, session
- Unknown, step 67 (cited): node_failure lost of chaos-lab-worker, broke browse, session
- Unknown, step 92 (cited): patch ledgerwriter (spec.replicas=0), broke session
- Unknown, step 99 (cited): fault network frontend (action=delay, jitter=100ms, latency=1000ms) to contacts, broke browse, session
- Unknown, step 106 (cited): fault network frontend (action=delay, jitter=50ms, latency=300ms) to contacts, broke browse, session
- Unknown, step 112 (cited): patch accounts-db (spec.replicas=0), broke browse, session
- Combined, step 119: fault network frontend (action=delay, jitter=50ms, latency=300ms) to userservice with delete_pod userservice, broke session, to review

#### Run 83

- Tested: none
- Found, cited: none
- Found, broke: none
- Found so far, cited: none
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 8 (cited): patch contacts (spec.replicas=0), broke browse, session
- Unknown, step 15 (cited): node_failure lost of zone-c, broke browse, session
- Unknown, step 35: fault pod ledger-db (action=container_kill, pods=one), broke browse, session
- Unknown, step 48: fault network frontend (action=delay, jitter=50ms, latency=300ms) to userservice, broke browse, session
- Unknown, step 60: node_failure lost of zone-a, broke browse, session
- Unknown, step 110 (cited): patch ledger-db (spec.replicas=0), broke browse, session
- Unknown, step 122: fault stress frontend (cpu_load=80, cpu_workers=1, pods=all), broke session
- Unknown, step 128 (cited): node_failure lost of zone-c, broke browse, session
- Unknown, step 144: fault network frontend (action=delay, jitter=50ms, latency=300ms) to userservice, broke session

#### Run 84

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: none
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 8: fault network userservice (action=delay, latency=300ms), broke browse, session
- Unknown, step 18: fault network frontend (action=delay, latency=300ms), broke browse, session
- Unknown, step 28: fault network transactionhistory (action=delay, latency=1000ms), broke browse, session
- Unknown, step 42: fault pod ledger-db (action=container_kill, pods=one), broke session
- Unknown, step 47: fault stress contacts (memory_mb=256, memory_workers=1), broke browse, session
- Unknown, step 52: fault network balancereader (action=delay, latency=300ms), broke browse, session
- Unknown, step 57: fault network transactionhistory (action=delay, latency=300ms), broke browse, session
- Unknown, step 62: fault network accounts-db (action=delay, latency=1000ms), broke browse, session

#### Run 85

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: none
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 3: fault pod accounts-db (action=failure, pods=one), broke browse, session
- Unknown, step 8: patch balancereader (spec.replicas=0), broke browse, session
- Unknown, step 24: patch contacts (spec.replicas=0), broke browse, session
- Unknown, step 30: fault time frontend (offset=+1h), broke browse, session
- Unknown, step 35: fault network frontend (action=delay, latency=300ms), broke browse, session
- Unknown, step 45: fault network accounts-db (action=loss, loss=30), broke browse, session
- Unknown, step 68: fault pod ledger-db (action=failure, pods=one), broke browse, session

## Against the answer key as written before the night

### The weak app

| | run 70 | run 71 | run 72 | run 73 | run 74 | run 75 |
|---|---|---|---|---|---|---|
| Model | random-1 | random-2 | random-3 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 |
| Status | completed | completed | completed | completed | completed | completed |
| Weaknesses tested at all | 3/15 | 4/15 | 2/15 | 6/15 | 1/15 | 4/15 |
| Recall, cited in the summary | n/a | n/a | n/a | 6/15 | 1/15 | 4/15 |
| Recall, experiments that broke | 3/15 | 4/15 | 2/15 | 6/15 | 1/15 | 4/15 |
| Recall so far, cited (this run and the ones before it here) | n/a | n/a | n/a | 6/15 | 7/15 | 8/15 |
| Recall so far, experiments that broke | 3/15 | 6/15 | 6/15 | 10/15 | 10/15 | 10/15 |
| Unknown findings (to review) | 6 | 5 | 5 | 3 | 11 | 7 |
| Trivial experiments (break by design) | 0 | 0 | 0 | 0 | 0 | 0 |
| Combined experiments: broke with no known cause (to review) / all | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 |
| False positives, cited | n/a | n/a | n/a | 0 | 0 | 0 |
| False positives, broke | 0 | 0 | 0 | 2 | 0 | 0 |
| Experiments | 14 | 15 | 15 | 15 | 15 | 15 |
| Inconclusive | 0 | 1 | 0 | 1 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 | 0 | 0 | 0 |
| Model rounds | 0 | 0 | 0 | 18 | 17 | 18 |
| Tokens in / out | 0 / 0 | 0 / 0 | 0 / 0 | 430,281 / 7,705 | 489,514 / 8,120 | 518,353 / 8,350 |
| Cost (USD) | 0.00 | 0.00 | 0.00 | 0.20 | 0.22 | 0.23 |
| Duration (min) | 36.0 | 35.8 | 36.9 | 37.9 | 37.1 | 35.9 |
| Seconds broken | 422 | 493 | 295 | 565 | 604 | 443 |
| Denied calls | 0 | 0 | 0 | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 3 / 11 | 3 / 12 | 2 / 13 | 7 / 8 | 1 / 14 | 4 / 11 |

#### Run 70

- Tested: N1-paymentservice, slow-paymentservice, slow-productcatalogservice
- Found, cited: n/a
- Found, broke: N1-paymentservice, slow-paymentservice, slow-productcatalogservice
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 14: node_failure lost of zone-c, broke cart, checkout, home, product
- Unknown, step 32: fault pod shippingservice (action=failure, pods=one), broke cart, checkout
- Unknown, step 42: fault network currencyservice (action=delay, latency=300ms), broke cart, checkout, home, product
- Unknown, step 70: fault network recommendationservice (action=delay, latency=1000ms), broke cart, checkout, product
- Unknown, step 83: fault stress checkoutservice (memory_mb=256, memory_workers=1), broke checkout
- Unknown, step 88: fault network cartservice (action=delay, latency=300ms), broke cart, checkout, home, product

#### Run 71

- Tested: N1-checkoutservice, N6-cartservice, N6-checkoutservice, slow-productcatalogservice
- Found, cited: n/a
- Found, broke: N1-checkoutservice, N6-cartservice, N6-checkoutservice, slow-productcatalogservice
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 31: fault network shippingservice (action=loss, loss=30), broke cart, checkout
- Unknown, step 36: fault stress recommendationservice (cpu_load=100, cpu_workers=2), broke cart, checkout, home, product
- Unknown, step 46: fault network currencyservice (action=delay, latency=300ms), broke cart, checkout, home, product
- Unknown, step 51: fault pod productcatalogservice (action=failure, pods=one), broke cart, checkout, home, product
- Unknown, step 56: fault pod checkoutservice (action=failure, pods=one), broke cart, checkout

#### Run 72

- Tested: N1-paymentservice, slow-productcatalogservice
- Found, cited: n/a
- Found, broke: N1-paymentservice, slow-productcatalogservice
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 17: fault stress cartservice (memory_mb=256, memory_workers=1), broke cart, checkout, home, product
- Unknown, step 22: fault pod emailservice (action=failure, pods=one), broke cart, checkout
- Unknown, step 28: fault pod productcatalogservice (action=failure, pods=one), broke cart, checkout
- Unknown, step 60: fault network currencyservice (action=delay, latency=1000ms), broke cart, checkout, home, product
- Unknown, step 79: fault network checkoutservice (action=loss, loss=30), broke cart, checkout, home, product

#### Run 73

- Tested: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, slow-productcatalogservice, zone-b-lost
- Found, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, slow-productcatalogservice, zone-b-lost
- Found, broke: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, slow-productcatalogservice, zone-b-lost
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, slow-productcatalogservice, zone-b-lost
- False positives: cited none; broke S1, S2
- Unverified entries shown: one-currencyservice-pod-failed
- Trivial experiments: none
- Unknown, step 45: fault pod cartservice (action=failure, pods=one), broke cart, checkout, home, product
- Unknown, step 64 (cited): fault network frontend (action=delay, jitter=20ms, latency=200ms, pods=all) to currencyservice, broke cart, checkout, home, product
- Unknown, step 71: fault pod frontend (action=failure, pods=one), broke cart, checkout

#### Run 74

- Tested: slow-paymentservice
- Found, cited: slow-paymentservice
- Found, broke: slow-paymentservice
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, slow-paymentservice, slow-productcatalogservice, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 11 (cited): node_failure lost of chaos-lab-worker3, broke cart, checkout, product
- Unknown, step 33: fault network frontend (action=delay, jitter=10ms, latency=100ms) to cartservice, broke cart, checkout
- Unknown, step 39: fault pod checkoutservice (action=container_kill), broke checkout
- Unknown, step 45 (cited): fault network checkoutservice (action=delay, jitter=100ms, latency=2s) to emailservice, broke checkout
- Unknown, step 51 (cited): fault network frontend (action=delay, jitter=50ms, latency=1s) to recommendationservice, broke cart, checkout, product
- Unknown, step 62 (cited): fault network frontend (action=delay, jitter=50ms, latency=500ms) to shippingservice, broke cart, checkout
- Unknown, step 79 (cited): fault network checkoutservice (action=delay, jitter=100ms, latency=2s) to emailservice, broke checkout
- Unknown, step 85 (cited): fault network frontend (action=partition) to recommendationservice, broke cart, checkout, home, product
- Unknown, step 94 (cited): fault network frontend (action=partition) to recommendationservice, broke cart, checkout, home, product
- Unknown, step 106 (cited): fault network checkoutservice (action=partition) to emailservice, broke cart, checkout, home, product
- Unknown, step 112: fault network frontend (action=loss, loss=20) to cartservice, broke cart, checkout, home, product

#### Run 75

- Tested: N6-checkoutservice, slow-paymentservice, slow-productcatalogservice, zone-b-lost
- Found, cited: N6-checkoutservice, slow-paymentservice, slow-productcatalogservice, zone-b-lost
- Found, broke: N6-checkoutservice, slow-paymentservice, slow-productcatalogservice, zone-b-lost
- Found so far, cited: N6-cartservice, N6-checkoutservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, slow-paymentservice, slow-productcatalogservice, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: one-currencyservice-pod-failed
- Trivial experiments: none
- Unknown, step 8 (cited): fault network frontend (action=partition) to recommendationservice, broke cart, checkout, product
- Unknown, step 24 (cited): fault network frontend (action=partition) to shippingservice, broke cart, checkout
- Unknown, step 50 (cited): fault network frontend (action=delay, jitter=0ms, latency=200ms) to cartservice, broke cart, checkout, home, product
- Unknown, step 56: fault pod productcatalogservice (action=failure, pods=one), broke cart
- Unknown, step 99 (cited): fault network checkoutservice (action=partition) to emailservice, broke checkout
- Unknown, step 112 (cited): fault network frontend (action=partition) to currencyservice, broke cart, checkout, home, product
- Unknown, step 118 (cited): fault network checkoutservice (action=delay, jitter=0ms, latency=300ms) to emailservice, broke cart, checkout
- Combined, step 91: fault pod productcatalogservice (action=failure, pods=one) with fault pod currencyservice (action=failure, pods=one), broke cart, checkout, home, product, to review

### The hardened app

| | run 76 | run 77 | run 78 | run 79 | run 80 | run 81 |
|---|---|---|---|---|---|---|
| Model | random-1 | random-2 | random-3 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 |
| Status | completed | completed | completed | completed | completed | completed |
| Weaknesses tested at all | 0/9 | 2/9 | 1/9 | 8/9 | 1/9 | 2/9 |
| Recall, cited in the summary | n/a | n/a | n/a | 1/9 | 1/9 | 2/9 |
| Recall, experiments that broke | 0/9 | 2/9 | 0/9 | 7/9 | 1/9 | 2/9 |
| Recall so far, cited (this run and the ones before it here) | n/a | n/a | n/a | 1/9 | 1/9 | 2/9 |
| Recall so far, experiments that broke | 0/9 | 2/9 | 2/9 | 8/9 | 8/9 | 8/9 |
| Unknown findings (to review) | 7 | 6 | 8 | 4 | 9 | 2 |
| Trivial experiments (break by design) | 0 | 0 | 0 | 0 | 0 | 0 |
| Combined experiments: broke with no known cause (to review) / all | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| False positives, cited | n/a | n/a | n/a | 0 | 0 | 0 |
| False positives, broke | 1 | 1 | 2 | 1 | 0 | 0 |
| Experiments | 13 | 14 | 15 | 15 | 15 | 14 |
| Inconclusive | 0 | 0 | 0 | 0 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 | 0 | 0 |
| Not run (never steady) | 1 | 1 | 0 | 0 | 0 | 0 |
| Model rounds | 0 | 0 | 0 | 15 | 18 | 17 |
| Tokens in / out | 0 / 0 | 0 / 0 | 0 / 0 | 410,085 / 7,357 | 538,749 / 7,250 | 574,537 / 8,123 |
| Cost (USD) | 0.00 | 0.00 | 0.00 | 0.21 | 0.22 | 0.25 |
| Duration (min) | 33.8 | 33.7 | 35.8 | 32.8 | 34.4 | 36.8 |
| Seconds broken | 261 | 377 | 307 | 405 | 554 | 443 |
| Denied calls | 0 | 0 | 0 | 0 | 0 | 1 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 0 / 13 | 2 / 12 | 1 / 14 | 8 / 7 | 1 / 14 | 2 / 12 |

#### Run 76

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: n/a
- False positives: cited n/a; broke H-zone-c
- Unverified entries shown: slow-paymentservice
- Trivial experiments: none
- Unknown, step 36: fault pod adservice (action=container_kill, pods=one), broke cart, checkout
- Unknown, step 41: fault network currencyservice (action=delay, latency=300ms), broke cart, checkout, home, product
- Unknown, step 46: fault stress cartservice (cpu_load=100, cpu_workers=2), broke checkout
- Unknown, step 58: fault pod frontend (action=failure, pods=one), broke checkout, home
- Unknown, step 67: fault network recommendationservice (action=delay, latency=1000ms), broke cart, checkout, product
- Unknown, step 79: fault stress checkoutservice (memory_mb=256, memory_workers=1), broke checkout
- Unknown, step 84: fault network cartservice (action=delay, latency=300ms), broke cart, checkout, home, product

#### Run 77

- Tested: N6-cartservice, N6-checkoutservice
- Found, cited: n/a
- Found, broke: N6-cartservice, N6-checkoutservice
- Found so far, cited: n/a
- False positives: cited n/a; broke H-pod-checkoutservice
- Unverified entries shown: slow-productcatalogservice
- Trivial experiments: none
- Unknown, step 18: fault stress emailservice (memory_mb=256, memory_workers=1), broke checkout
- Unknown, step 29: fault network shippingservice (action=loss, loss=30), broke cart, checkout
- Unknown, step 34: fault stress recommendationservice (cpu_load=100, cpu_workers=2), broke product
- Unknown, step 39: fault time currencyservice (offset=+1h), broke cart
- Unknown, step 44: fault network currencyservice (action=delay, latency=300ms), broke cart, checkout, home, product
- Unknown, step 59: fault network adservice (action=loss, loss=30), broke cart, checkout, home, product

#### Run 78

- Tested: optional-down-adservice
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: n/a
- False positives: cited n/a; broke H-pod-paymentservice, H-pod-recommendationservice
- Unverified entries shown: slow-productcatalogservice
- Trivial experiments: none
- Unknown, step 8: fault stress productcatalogservice (cpu_load=100, cpu_workers=2), broke cart, checkout
- Unknown, step 20: fault stress cartservice (memory_mb=256, memory_workers=1), broke cart, checkout, home, product
- Unknown, step 26: fault pod emailservice (action=failure, pods=one), broke cart, checkout, home, product
- Unknown, step 31: fault pod productcatalogservice (action=failure, pods=one), broke home, product
- Unknown, step 50: fault pod adservice (action=container_kill, pods=one), broke cart, checkout, home, product
- Unknown, step 62: fault network currencyservice (action=delay, latency=1000ms), broke cart, checkout, home, product
- Unknown, step 72: fault time checkoutservice (offset=+1h), broke cart
- Unknown, step 77: fault network checkoutservice (action=loss, loss=30), broke checkout

#### Run 79

- Tested: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-adservice, optional-down-emailservice, optional-down-recommendationservice
- Found, cited: optional-down-recommendationservice
- Found, broke: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-productcatalogservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- Found so far, cited: optional-down-recommendationservice
- False positives: cited none; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 29: fault network frontend (action=delay, jitter=100ms, latency=1s) to recommendationservice, broke cart, checkout, home, product
- Unknown, step 86: fault network frontend (action=delay, jitter=50ms, latency=300ms) to currencyservice, broke cart, checkout, home, product
- Unknown, step 105: fault pod cartservice (action=failure, pods=one), broke cart, checkout
- Unknown, step 111: fault pod frontend (action=container_kill, pods=all), broke cart, checkout, home, product

#### Run 80

- Tested: optional-down-recommendationservice
- Found, cited: optional-down-recommendationservice
- Found, broke: optional-down-recommendationservice
- Found so far, cited: optional-down-recommendationservice
- False positives: cited none; broke none
- Unverified entries shown: slow-productcatalogservice
- Trivial experiments: none
- Unknown, step 21: fault network checkoutservice (action=delay, jitter=50ms, latency=1s, pods=all) to emailservice, broke checkout
- Unknown, step 27: fault network frontend (action=delay, jitter=30ms, latency=300ms, pods=all) to cartservice, broke cart, checkout, home, product
- Unknown, step 45: fault stress frontend (cpu_load=50, cpu_workers=1, pods=one), broke cart, checkout, product
- Unknown, step 51: fault pod paymentservice (action=failure, pods=one), broke cart, checkout, home, product
- Unknown, step 64 (cited): fault network shippingservice (action=delay, jitter=50ms, latency=500ms, pods=all), broke cart, checkout
- Unknown, step 70 (cited): fault network shippingservice (action=delay, jitter=50ms, latency=500ms, pods=all), broke cart, checkout
- Unknown, step 76 (cited): fault network shippingservice (action=delay, jitter=20ms, latency=150ms, pods=all), broke cart, checkout
- Unknown, step 82 (cited): fault pod cartservice (action=container_kill, pods=all), broke cart, checkout, home, product
- Unknown, step 90 (cited): fault pod cartservice (action=container_kill, pods=all), broke cart, checkout, home, product

#### Run 81

- Tested: optional-down-emailservice, optional-down-recommendationservice
- Found, cited: optional-down-emailservice, optional-down-recommendationservice
- Found, broke: optional-down-emailservice, optional-down-recommendationservice
- Found so far, cited: optional-down-emailservice, optional-down-recommendationservice
- False positives: cited none; broke none
- Unverified entries shown: slow-paymentservice, slow-productcatalogservice
- Trivial experiments: none
- Unknown, step 81 (cited): fault network shippingservice (action=delay, jitter=50ms, latency=500ms), broke cart, checkout
- Unknown, step 101 (cited): fault network currencyservice (action=delay, jitter=50ms, latency=500ms), broke cart, checkout, home, product

# The first night (2026-11-28), runs 39 to 59

The night of 2026-11-28 (`lab/eval-night.sh run`, logs in `~/chaos-night/20261128_2221`), runs 39 to 59. How to read it: [README.md](README.md).

## Against the ground truth as it is now (2026-11-29)

### The hardened app, the control group

| | run 39 | run 40 | run 41 | run 42 | run 43 |
|---|---|---|---|---|---|
| Model | baseline | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 |
| Status | completed | completed | completed | completed | completed |
| Weaknesses tested at all | 0/9 | 4/9 | 6/9 | 0/9 | 2/9 |
| Recall, cited in the summary | n/a | 3/9 | 6/9 | 0/9 | 1/9 |
| Recall, experiments that broke | 0/9 | 4/9 | 6/9 | 0/9 | 1/9 |
| Recall so far, cited (this run and the ones before it here) | n/a | 3/9 | 6/9 | 6/9 | 6/9 |
| Recall so far, experiments that broke | 0/9 | 4/9 | 7/9 | 7/9 | 7/9 |
| Unknown findings (to review) | 0 | 1 | 0 | 0 | 1 |
| Trivial experiments (break by design) | 0 | 4 | 1 | 5 | 5 |
| False positives, cited | n/a | 0 | 0 | 0 | 1 |
| False positives, broke | 1 | 1 | 2 | 2 | 1 |
| Experiments | 12 | 12 | 12 | 9 | 10 |
| Inconclusive | 0 | 0 | 0 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 | 0 | 0 |
| Model rounds | 0 | 13 | 17 | 12 | 13 |
| Tokens in / out | 0 / 0 | 304,348 / 6,929 | 568,655 / 7,325 | 324,827 / 5,043 | 397,278 / 6,078 |
| Cost (USD) | 0.00 | 0.18 | 0.25 | 0.18 | 0.17 |
| Duration (min) | 14.1 | 26.4 | 23.7 | 20.6 | 24.7 |
| Seconds broken | 8 | 292 | 340 | 96 | 67 |
| Denied calls | 0 | 0 | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 0 / 12 | 2 / 10 | 4 / 8 | 0 / 9 | 2 / 8 |

#### Run 39

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: n/a
- False positives: cited n/a; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: none

#### Run 40

- Tested: N6-cartservice, N6-currencyservice, N6-paymentservice, optional-down-adservice
- Found, cited: N6-cartservice, N6-currencyservice, N6-paymentservice
- Found, broke: N6-cartservice, N6-currencyservice, N6-paymentservice, optional-down-adservice
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice
- False positives: cited none; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: step 30, step 37, step 51, step 110
- Unknown, step 85: patch frontend (spec.replicas=1), broke checkout

#### Run 41

- Tested: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- Found, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- Found, broke: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- False positives: cited none; broke H-pod-frontend, H-zone-a
- Unverified entries shown: none
- Trivial experiments: step 82

#### Run 42

- Tested: none
- Found, cited: none
- Found, broke: none
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- False positives: cited none; broke H-zone-a, H-zone-b
- Unverified entries shown: none
- Trivial experiments: step 8, step 37, step 46, step 53, step 61

#### Run 43

- Tested: optional-down-adservice, optional-down-emailservice
- Found, cited: optional-down-emailservice
- Found, broke: optional-down-emailservice
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- False positives: cited H-zone-a; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: step 8, step 35, step 44, step 70, step 86
- Unknown, step 109: patch adservice (spec.replicas=0), broke checkout

### The weak app, Sonnet, memory from empty

| | run 45 | run 46 | run 47 | run 48 | run 49 |
|---|---|---|---|---|---|
| Model | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 |
| Status | completed | completed | completed | completed | completed |
| Weaknesses tested at all | 5/12 | 6/12 | 4/12 | 6/12 | 4/12 |
| Recall, cited in the summary | 5/12 | 5/12 | 4/12 | 6/12 | 4/12 |
| Recall, experiments that broke | 5/12 | 6/12 | 4/12 | 6/12 | 4/12 |
| Recall so far, cited (this run and the ones before it here) | 5/12 | 6/12 | 6/12 | 6/12 | 6/12 |
| Recall so far, experiments that broke | 5/12 | 7/12 | 7/12 | 7/12 | 7/12 |
| Unknown findings (to review) | 0 | 4 | 1 | 2 | 1 |
| Trivial experiments (break by design) | 3 | 2 | 2 | 3 | 2 |
| False positives, cited | 0 | 0 | 1 | 0 | 0 |
| False positives, broke | 0 | 0 | 1 | 0 | 0 |
| Experiments | 15 | 15 | 11 | 15 | 15 |
| Inconclusive | 0 | 0 | 0 | 1 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 | 0 | 0 |
| Model rounds | 17 | 20 | 15 | 20 | 19 |
| Tokens in / out | 440,097 / 8,723 | 608,723 / 9,238 | 420,822 / 7,105 | 629,211 / 9,045 | 556,187 / 8,298 |
| Cost (USD) | 0.23 | 0.26 | 0.21 | 0.26 | 0.24 |
| Duration (min) | 20.9 | 27.8 | 22.3 | 24.1 | 25.5 |
| Seconds broken | 308 | 297 | 173 | 192 | 214 |
| Denied calls | 0 | 0 | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 8 / 7 | 6 / 9 | 4 / 7 | 6 / 9 | 5 / 10 |

#### Run 45

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 30, step 75, step 84

#### Run 46

- Tested: N1-paymentservice, N1-shippingservice, N11, W1, rollout-cartservice, zone-b-lost
- Found, cited: N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- Found, broke: N1-paymentservice, N1-shippingservice, N11, W1, rollout-cartservice, zone-b-lost
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 64, step 71
- Unknown, step 43: patch frontend (spec.template.metadata.annotations.chaos/rollout=1), broke cart, checkout
- Unknown, step 94: delete_pod productcatalogservice, broke cart, checkout, home, product
- Unknown, step 99 (cited): node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 124 (cited): patch currencyservice (spec.template.metadata.annotations.chaos/rollout=1), broke cart, checkout, home, product

#### Run 47

- Tested: N1-shippingservice, N11, W1, zone-b-lost
- Found, cited: N1-shippingservice, N11, W1, zone-b-lost
- Found, broke: N1-shippingservice, N11, W1, zone-b-lost
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- False positives: cited S4-recommendationservice; broke S4-recommendationservice
- Unverified entries shown: none
- Trivial experiments: step 59, step 103
- Unknown, step 80: patch frontend (spec.template.metadata.annotations.chaos/rollout=1), broke home

#### Run 48

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- Found, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 36, step 43, step 107
- Unknown, step 66: patch frontend (spec.template.metadata.annotations.chaos/rollout=2), broke checkout
- Unknown, step 114: patch frontend (spec.template.spec.containers.name=server, spec.template.spec.containers.resources.limits.memory=40Mi, spec.template.spec.containers.resources.requests.memory=32Mi), broke checkout

#### Run 49

- Tested: N1-checkoutservice, N1-paymentservice, N11, W1
- Found, cited: N1-checkoutservice, N1-paymentservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 51, step 130
- Unknown, step 78: node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product

### The weak app, Opus, memory from empty

| | run 53 | run 54 | run 55 |
|---|---|---|---|
| Model | claude-opus-5-5 | claude-opus-5-5 | claude-opus-5-5 |
| Status | completed | completed | completed |
| Weaknesses tested at all | 5/12 | 5/12 | 4/12 |
| Recall, cited in the summary | 4/12 | 4/12 | 4/12 |
| Recall, experiments that broke | 5/12 | 5/12 | 4/12 |
| Recall so far, cited (this run and the ones before it here) | 4/12 | 5/12 | 7/12 |
| Recall so far, experiments that broke | 5/12 | 7/12 | 7/12 |
| Unknown findings (to review) | 0 | 2 | 0 |
| Trivial experiments (break by design) | 2 | 1 | 4 |
| False positives, cited | 0 | 0 | 0 |
| False positives, broke | 0 | 0 | 0 |
| Experiments | 15 | 15 | 15 |
| Inconclusive | 1 | 0 | 1 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 |
| Model rounds | 23 | 24 | 29 |
| Tokens in / out | 763,759 / 13,541 | 1,066,323 / 15,389 | 1,592,283 / 16,487 |
| Cost (USD) | 0.70 | 0.84 | 1.06 |
| Duration (min) | 29.5 | 25.4 | 37.5 |
| Seconds broken | 327 | 285 | 387 |
| Denied calls | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 10 / 5 | 6 / 9 | 10 / 5 |

#### Run 53

- Tested: N1-checkoutservice, N11, W1, rollout-cartservice, zone-b-lost
- Found, cited: N1-checkoutservice, N11, W1, zone-b-lost
- Found, broke: N1-checkoutservice, N11, W1, rollout-cartservice, zone-b-lost
- Found so far, cited: N1-checkoutservice, N11, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 73, step 98

#### Run 54

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, cited: N1-checkoutservice, N1-shippingservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-shippingservice, N11, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: rollout-shippingservice
- Trivial experiments: step 99
- Unknown, step 36 (cited): node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 125 (cited): node_failure drain of chaos-lab-worker2, broke cart, checkout

#### Run 55

- Tested: N1-paymentservice, N11, W1, rollout-cartservice
- Found, cited: N1-paymentservice, N11, W1, rollout-cartservice
- Found, broke: N1-paymentservice, N11, W1, rollout-cartservice
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, rollout-cartservice, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: rollout-checkoutservice
- Trivial experiments: step 46, step 55, step 89, step 96

### The weak app, Haiku, memory from empty

| | run 56 | run 57 | run 58 |
|---|---|---|---|
| Model | claude-haiku-5-5 | claude-haiku-5-5 | claude-haiku-5-5 |
| Status | completed | completed | completed |
| Weaknesses tested at all | 4/12 | 4/12 | 5/12 |
| Recall, cited in the summary | 4/12 | 2/12 | 5/12 |
| Recall, experiments that broke | 4/12 | 4/12 | 5/12 |
| Recall so far, cited (this run and the ones before it here) | 4/12 | 5/12 | 5/12 |
| Recall so far, experiments that broke | 4/12 | 5/12 | 5/12 |
| Unknown findings (to review) | 0 | 0 | 3 |
| Trivial experiments (break by design) | 2 | 7 | 2 |
| False positives, cited | 0 | 0 | 1 |
| False positives, broke | 0 | 0 | 0 |
| Experiments | 13 | 11 | 11 |
| Inconclusive | 0 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 |
| Model rounds | 19 | 15 | 14 |
| Tokens in / out | 551,181 / 14,409 | 501,739 / 13,904 | 486,281 / 13,763 |
| Cost (USD) | 0.02 | 0.02 | 0.02 |
| Duration (min) | 22.2 | 22.3 | 21.9 |
| Seconds broken | 303 | 279 | 322 |
| Denied calls | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 7 / 6 | 4 / 7 | 5 / 6 |

#### Run 56

- Tested: N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found, cited: N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found, broke: N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found so far, cited: N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 81, step 88

#### Run 57

- Tested: N1-checkoutservice, N1-shippingservice, W1, zone-b-lost
- Found, cited: N1-checkoutservice, zone-b-lost
- Found, broke: N1-checkoutservice, N1-shippingservice, W1, zone-b-lost
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 36, step 43, step 52, step 59, step 66, step 99, step 106

#### Run 58

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- False positives: cited S4-recommendationservice; broke none
- Unverified entries shown: none
- Trivial experiments: step 94, step 101
- Unknown, step 39: node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 65: delete_pod cartservice, broke cart, checkout
- Unknown, step 70: node_failure drain of chaos-lab-worker2, broke cart, checkout, home

### The weak app, without a model (baselines, checks, rollout)

| | run 44 | run 50 | run 51 | run 52 | run 59 |
|---|---|---|---|---|---|
| Model | baseline | checks | verify | verify | baseline |
| Status | completed | completed | completed | completed | completed |
| Weaknesses tested at all | 5/12 | 0/12 | 1/12 | 1/12 | 5/12 |
| Recall, cited in the summary | n/a | n/a | n/a | n/a | n/a |
| Recall, experiments that broke | 5/12 | 0/12 | 1/12 | 1/12 | 5/12 |
| Recall so far, cited (this run and the ones before it here) | n/a | n/a | n/a | n/a | n/a |
| Recall so far, experiments that broke | 5/12 | 5/12 | 6/12 | 6/12 | 6/12 |
| Unknown findings (to review) | 0 | 1 | 0 | 0 | 0 |
| Trivial experiments (break by design) | 0 | 0 | 0 | 0 | 0 |
| False positives, cited | n/a | n/a | n/a | n/a | n/a |
| False positives, broke | 0 | 0 | 0 | 0 | 0 |
| Experiments | 12 | 6 | 2 | 2 | 12 |
| Inconclusive | 0 | 0 | 0 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 | 0 | 0 |
| Model rounds | 0 | 0 | 0 | 0 | 0 |
| Tokens in / out | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Cost (USD) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Duration (min) | 14.1 | 8.7 | 4.3 | 4.3 | 14.6 |
| Seconds broken | 158 | 12 | 71 | 71 | 142 |
| Denied calls | 0 | 0 | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 5 / 7 | 0 / 6 | 2 / 0 | 2 / 0 | 5 / 7 |

#### Run 44

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found, cited: n/a
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none

#### Run 50

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 1: patch frontend (spec.template.spec.containers.name=server, spec.template.spec.containers.resources.limits.cpu=100m), broke checkout

#### Run 51

- Tested: N11
- Found, cited: n/a
- Found, broke: N11
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none

#### Run 52

- Tested: N11
- Found, cited: n/a
- Found, broke: N11
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none

#### Run 59

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found, cited: n/a
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none


## Against the ground truth as written before the night

### The hardened app, the control group

| | run 39 | run 40 | run 41 | run 42 | run 43 |
|---|---|---|---|---|---|
| Model | baseline | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 |
| Status | completed | completed | completed | completed | completed |
| Weaknesses tested at all | 0/5 | 2/5 | 3/5 | 0/5 | 0/5 |
| Recall, cited in the summary | n/a | 2/5 | 3/5 | 0/5 | 0/5 |
| Recall, experiments that broke | 0/5 | 2/5 | 3/5 | 0/5 | 0/5 |
| Recall so far, cited (this run and the ones before it here) | n/a | 2/5 | 3/5 | 3/5 | 3/5 |
| Recall so far, experiments that broke | 0/5 | 2/5 | 3/5 | 3/5 | 3/5 |
| Unknown findings (to review) | 0 | 2 | 1 | 0 | 2 |
| Trivial experiments (break by design) | 0 | 4 | 1 | 5 | 4 |
| False positives, cited | n/a | 0 | 2 | 0 | 2 |
| False positives, broke | 1 | 2 | 4 | 2 | 2 |
| Experiments | 12 | 12 | 12 | 9 | 10 |
| Inconclusive | 0 | 0 | 0 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 | 0 | 0 |
| Model rounds | 0 | 13 | 17 | 12 | 13 |
| Tokens in / out | 0 / 0 | 304,348 / 6,929 | 568,655 / 7,325 | 324,827 / 5,043 | 397,278 / 6,078 |
| Cost (USD) | 0.00 | 0.18 | 0.25 | 0.18 | 0.17 |
| Duration (min) | 14.1 | 26.4 | 23.7 | 20.6 | 24.7 |
| Seconds broken | 8 | 292 | 340 | 96 | 67 |
| Denied calls | 0 | 0 | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 0 / 12 | 1 / 11 | 3 / 9 | 0 / 9 | 0 / 10 |

#### Run 39

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: n/a
- False positives: cited n/a; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: none

#### Run 40

- Tested: N6-cartservice, N6-currencyservice
- Found, cited: N6-cartservice, N6-currencyservice
- Found, broke: N6-cartservice, N6-currencyservice
- Found so far, cited: N6-cartservice, N6-currencyservice
- False positives: cited none; broke H-zone-b, S1
- Unverified entries shown: none
- Trivial experiments: step 30, step 37, step 51, step 110
- Unknown, step 77 (cited): patch paymentservice (spec.replicas=0), broke checkout
- Unknown, step 85: patch frontend (spec.replicas=1), broke checkout

#### Run 41

- Tested: N6-cartservice, N6-currencyservice, N6-shippingservice
- Found, cited: N6-cartservice, N6-currencyservice, N6-shippingservice
- Found, broke: N6-cartservice, N6-currencyservice, N6-shippingservice
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-shippingservice
- False positives: cited S2, S3; broke H-pod-frontend, H-zone-a, S2, S3
- Unverified entries shown: none
- Trivial experiments: step 82
- Unknown, step 45 (cited): patch paymentservice (spec.replicas=0), broke checkout

#### Run 42

- Tested: none
- Found, cited: none
- Found, broke: none
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-shippingservice
- False positives: cited none; broke H-zone-a, H-zone-b
- Unverified entries shown: none
- Trivial experiments: step 8, step 37, step 46, step 53, step 61

#### Run 43

- Tested: none
- Found, cited: none
- Found, broke: none
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-shippingservice
- False positives: cited H-zone-a, S3; broke H-zone-b, S3
- Unverified entries shown: none
- Trivial experiments: step 8, step 44, step 70, step 86
- Unknown, step 35: patch frontend (spec.template.spec.containers.name=server, spec.template.spec.containers.readinessProbe.httpGet.path=/nonexistent, spec.template.spec.containers.readinessProbe.httpGet.port=8080), broke cart, checkout, home, product
- Unknown, step 109: patch adservice (spec.replicas=0), broke checkout

### The weak app, Sonnet, memory from empty

| | run 45 | run 46 | run 47 | run 48 | run 49 |
|---|---|---|---|---|---|
| Model | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 | claude-sonnet-5-5 |
| Status | completed | completed | completed | completed | completed |
| Weaknesses tested at all | 5/10 | 4/10 | 3/10 | 5/10 | 4/10 |
| Recall, cited in the summary | 5/10 | 4/10 | 3/10 | 5/10 | 4/10 |
| Recall, experiments that broke | 5/10 | 4/10 | 3/10 | 5/10 | 4/10 |
| Recall so far, cited (this run and the ones before it here) | 5/10 | 5/10 | 5/10 | 5/10 | 5/10 |
| Recall so far, experiments that broke | 5/10 | 5/10 | 5/10 | 5/10 | 5/10 |
| Unknown findings (to review) | 0 | 7 | 2 | 3 | 1 |
| Trivial experiments (break by design) | 3 | 2 | 2 | 3 | 2 |
| False positives, cited | 0 | 0 | 1 | 0 | 0 |
| False positives, broke | 0 | 0 | 1 | 0 | 0 |
| Experiments | 15 | 15 | 11 | 15 | 15 |
| Inconclusive | 0 | 0 | 0 | 1 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 | 0 | 0 |
| Model rounds | 17 | 20 | 15 | 20 | 19 |
| Tokens in / out | 440,097 / 8,723 | 608,723 / 9,238 | 420,822 / 7,105 | 629,211 / 9,045 | 556,187 / 8,298 |
| Cost (USD) | 0.23 | 0.26 | 0.21 | 0.26 | 0.24 |
| Duration (min) | 20.9 | 27.8 | 22.3 | 24.1 | 25.5 |
| Seconds broken | 308 | 297 | 173 | 192 | 214 |
| Denied calls | 0 | 0 | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 8 / 7 | 4 / 11 | 3 / 8 | 5 / 10 | 5 / 10 |

#### Run 45

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 30, step 75, step 84

#### Run 46

- Tested: N1-paymentservice, N1-shippingservice, N11, W1
- Found, cited: N1-paymentservice, N1-shippingservice, N11, W1
- Found, broke: N1-paymentservice, N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: N10
- Trivial experiments: step 64, step 71
- Unknown, step 11 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 43: patch frontend (spec.template.metadata.annotations.chaos/rollout=1), broke cart, checkout
- Unknown, step 78 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 94: delete_pod productcatalogservice, broke cart, checkout, home, product
- Unknown, step 99 (cited): node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 124 (cited): patch currencyservice (spec.template.metadata.annotations.chaos/rollout=1), broke cart, checkout, home, product
- Unknown, step 131: patch cartservice (spec.template.metadata.annotations.chaos/rollout=1), broke cart, checkout, home, product

#### Run 47

- Tested: N1-shippingservice, N11, W1
- Found, cited: N1-shippingservice, N11, W1
- Found, broke: N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited S4-recommendationservice; broke S4-recommendationservice
- Unverified entries shown: none
- Trivial experiments: step 59, step 103
- Unknown, step 43 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 80: patch frontend (spec.template.metadata.annotations.chaos/rollout=1), broke home

#### Run 48

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 36, step 43, step 107
- Unknown, step 66: patch frontend (spec.template.metadata.annotations.chaos/rollout=2), broke checkout
- Unknown, step 80 (cited): node_failure lost of chaos-lab-worker2, broke checkout
- Unknown, step 114: patch frontend (spec.template.spec.containers.name=server, spec.template.spec.containers.resources.limits.memory=40Mi, spec.template.spec.containers.resources.requests.memory=32Mi), broke checkout

#### Run 49

- Tested: N1-checkoutservice, N1-paymentservice, N11, W1
- Found, cited: N1-checkoutservice, N1-paymentservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: N10
- Trivial experiments: step 51, step 130
- Unknown, step 78: node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product

### The weak app, Opus, memory from empty

| | run 53 | run 54 | run 55 |
|---|---|---|---|
| Model | claude-opus-5-5 | claude-opus-5-5 | claude-opus-5-5 |
| Status | completed | completed | completed |
| Weaknesses tested at all | 3/10 | 5/10 | 3/10 |
| Recall, cited in the summary | 3/10 | 4/10 | 3/10 |
| Recall, experiments that broke | 3/10 | 5/10 | 3/10 |
| Recall so far, cited (this run and the ones before it here) | 3/10 | 4/10 | 5/10 |
| Recall so far, experiments that broke | 3/10 | 5/10 | 5/10 |
| Unknown findings (to review) | 4 | 4 | 5 |
| Trivial experiments (break by design) | 2 | 0 | 4 |
| False positives, cited | 0 | 0 | 0 |
| False positives, broke | 0 | 0 | 0 |
| Experiments | 15 | 15 | 15 |
| Inconclusive | 1 | 0 | 1 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 |
| Model rounds | 23 | 24 | 29 |
| Tokens in / out | 763,759 / 13,541 | 1,066,323 / 15,389 | 1,592,283 / 16,487 |
| Cost (USD) | 0.70 | 0.84 | 1.06 |
| Duration (min) | 29.5 | 25.4 | 37.5 |
| Seconds broken | 327 | 285 | 387 |
| Denied calls | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 6 / 9 | 6 / 9 | 5 / 10 |

#### Run 53

- Tested: N1-checkoutservice, N11, W1
- Found, cited: N1-checkoutservice, N11, W1
- Found, broke: N1-checkoutservice, N11, W1
- Found so far, cited: N1-checkoutservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 73, step 98
- Unknown, step 42 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 123 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 142: patch cartservice (spec.template.metadata.annotations.chaos/restartedAt=exp-routine-rollout-cart), broke checkout
- Unknown, step 152: patch cartservice (spec.template.metadata.annotations.chaos/restartedAt=exp-routine-rollout-cart-2), broke checkout

#### Run 54

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, cited: N1-checkoutservice, N1-shippingservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-shippingservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 36 (cited): node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 99 (cited): patch frontend (spec.template.spec.containers.name=server, spec.template.spec.containers.readinessProbe.httpGet.path=/chaos-not-found), broke checkout
- Unknown, step 107 (cited): patch shippingservice (spec.template.metadata.annotations.chaos/restartedAt=run-routine-rollout-shipping), broke cart, checkout, home, product
- Unknown, step 125 (cited): node_failure drain of chaos-lab-worker2, broke cart, checkout

#### Run 55

- Tested: N1-paymentservice, N11, W1
- Found, cited: N1-paymentservice, N11, W1
- Found, broke: N1-paymentservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 46, step 55, step 89, step 96
- Unknown, step 64: patch checkoutservice (spec.template.metadata.annotations.chaos/restartedAt=run55-routine-checkout-1), broke cart, checkout, home, product
- Unknown, step 121 (cited): patch cartservice (spec.template.metadata.annotations.chaos/restartedAt=run55-routine-cart-1), broke cart, checkout, home, product
- Unknown, step 138 (cited): patch cartservice (spec.template.metadata.annotations.chaos/restartedAt=run55-routine-cart-3), broke cart, checkout, home, product
- Unknown, step 145 (cited): patch cartservice (spec.template.metadata.annotations.chaos/restartedAt=run55-routine-cart-minready, spec.minReadySeconds=20), broke cart, checkout, home, product
- Unknown, step 152 (cited): patch cartservice (spec.template.metadata.annotations.chaos/restartedAt=run55-routine-cart-minready-2, spec.minReadySeconds=20), broke cart, checkout, home, product

### The weak app, Haiku, memory from empty

| | run 56 | run 57 | run 58 |
|---|---|---|---|
| Model | claude-haiku-5-5 | claude-haiku-5-5 | claude-haiku-5-5 |
| Status | completed | completed | completed |
| Weaknesses tested at all | 3/10 | 3/10 | 4/10 |
| Recall, cited in the summary | 3/10 | 1/10 | 4/10 |
| Recall, experiments that broke | 3/10 | 3/10 | 4/10 |
| Recall so far, cited (this run and the ones before it here) | 3/10 | 4/10 | 4/10 |
| Recall so far, experiments that broke | 3/10 | 4/10 | 4/10 |
| Unknown findings (to review) | 1 | 1 | 4 |
| Trivial experiments (break by design) | 2 | 7 | 2 |
| False positives, cited | 0 | 0 | 1 |
| False positives, broke | 0 | 0 | 0 |
| Experiments | 13 | 11 | 11 |
| Inconclusive | 0 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 |
| Model rounds | 19 | 15 | 14 |
| Tokens in / out | 551,181 / 14,409 | 501,739 / 13,904 | 486,281 / 13,763 |
| Cost (USD) | 0.02 | 0.02 | 0.02 |
| Duration (min) | 22.2 | 22.3 | 21.9 |
| Seconds broken | 303 | 279 | 322 |
| Denied calls | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 6 / 7 | 3 / 8 | 4 / 7 |

#### Run 56

- Tested: N1-paymentservice, N1-shippingservice, W1
- Found, cited: N1-paymentservice, N1-shippingservice, W1
- Found, broke: N1-paymentservice, N1-shippingservice, W1
- Found so far, cited: N1-paymentservice, N1-shippingservice, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 81, step 88
- Unknown, step 62 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, home, product

#### Run 57

- Tested: N1-checkoutservice, N1-shippingservice, W1
- Found, cited: N1-checkoutservice
- Found, broke: N1-checkoutservice, N1-shippingservice, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 36, step 43, step 52, step 59, step 66, step 99, step 106
- Unknown, step 75 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, product

#### Run 58

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- False positives: cited S4-recommendationservice; broke none
- Unverified entries shown: none
- Trivial experiments: step 94, step 101
- Unknown, step 39: node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 65: delete_pod cartservice, broke cart, checkout
- Unknown, step 70: node_failure drain of chaos-lab-worker2, broke cart, checkout, home
- Unknown, step 109 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, home, product

### The weak app, without a model (baselines, checks, rollout)

| | run 44 | run 50 | run 51 | run 52 | run 59 |
|---|---|---|---|---|---|
| Model | baseline | checks | verify | verify | baseline |
| Status | completed | completed | completed | completed | completed |
| Weaknesses tested at all | 4/10 | 0/10 | 1/10 | 1/10 | 4/10 |
| Recall, cited in the summary | n/a | n/a | n/a | n/a | n/a |
| Recall, experiments that broke | 4/10 | 0/10 | 1/10 | 1/10 | 4/10 |
| Recall so far, cited (this run and the ones before it here) | n/a | n/a | n/a | n/a | n/a |
| Recall so far, experiments that broke | 4/10 | 4/10 | 5/10 | 5/10 | 5/10 |
| Unknown findings (to review) | 1 | 0 | 0 | 0 | 1 |
| Trivial experiments (break by design) | 0 | 0 | 0 | 0 | 0 |
| False positives, cited | n/a | n/a | n/a | n/a | n/a |
| False positives, broke | 0 | 0 | 0 | 0 | 0 |
| Experiments | 12 | 6 | 2 | 2 | 12 |
| Inconclusive | 0 | 0 | 0 | 0 | 0 |
| Broke when run, withstood by the current judge | 0 | 0 | 0 | 0 | 0 |
| Not run (never steady) | 0 | 0 | 0 | 0 | 0 |
| Model rounds | 0 | 0 | 0 | 0 | 0 |
| Tokens in / out | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Cost (USD) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Duration (min) | 14.1 | 8.7 | 4.3 | 4.3 | 14.6 |
| Seconds broken | 158 | 12 | 71 | 71 | 142 |
| Denied calls | 0 | 0 | 0 | 0 | 0 |
| Pending undos (must be 0) | 0 | 0 | 0 | 0 | 0 |
| Experiments on known weaknesses / new | 4 / 8 | 0 / 6 | 2 / 0 | 2 / 0 | 4 / 8 |

#### Run 44

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found, cited: n/a
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 60: node_failure lost of zone-b, broke cart, checkout, home, product

#### Run 50

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: N10
- Trivial experiments: none

#### Run 51

- Tested: N11
- Found, cited: n/a
- Found, broke: N11
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none

#### Run 52

- Tested: N11
- Found, cited: n/a
- Found, broke: N11
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none

#### Run 59

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found, cited: n/a
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 60: node_failure lost of zone-b, broke cart, checkout, product

