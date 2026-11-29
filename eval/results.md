# Eval results

The night of 2026-11-28 (`lab/eval-night.sh run`, logs in `~/chaos-night/20261128_2221`), runs 39 to 59. How to read it: [README.md](README.md).

# Against the ground truth as it is now (2026-11-29)

## The hardened app, the control group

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

### Run 39

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: n/a
- False positives: cited n/a; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: none

### Run 40

- Tested: N6-cartservice, N6-currencyservice, N6-paymentservice, optional-down-adservice
- Found, cited: N6-cartservice, N6-currencyservice, N6-paymentservice
- Found, broke: N6-cartservice, N6-currencyservice, N6-paymentservice, optional-down-adservice
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice
- False positives: cited none; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: step 30, step 37, step 51, step 110
- Unknown, step 85: patch frontend (spec.replicas=1), broke checkout

### Run 41

- Tested: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- Found, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- Found, broke: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- False positives: cited none; broke H-pod-frontend, H-zone-a
- Unverified entries shown: none
- Trivial experiments: step 82

### Run 42

- Tested: none
- Found, cited: none
- Found, broke: none
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- False positives: cited none; broke H-zone-a, H-zone-b
- Unverified entries shown: none
- Trivial experiments: step 8, step 37, step 46, step 53, step 61

### Run 43

- Tested: optional-down-adservice, optional-down-emailservice
- Found, cited: optional-down-emailservice
- Found, broke: optional-down-emailservice
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-paymentservice, N6-shippingservice, optional-down-emailservice, optional-down-recommendationservice
- False positives: cited H-zone-a; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: step 8, step 35, step 44, step 70, step 86
- Unknown, step 109: patch adservice (spec.replicas=0), broke checkout

## The weak app, Sonnet, memory from empty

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

### Run 45

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 30, step 75, step 84

### Run 46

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

### Run 47

- Tested: N1-shippingservice, N11, W1, zone-b-lost
- Found, cited: N1-shippingservice, N11, W1, zone-b-lost
- Found, broke: N1-shippingservice, N11, W1, zone-b-lost
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- False positives: cited S4-recommendationservice; broke S4-recommendationservice
- Unverified entries shown: none
- Trivial experiments: step 59, step 103
- Unknown, step 80: patch frontend (spec.template.metadata.annotations.chaos/rollout=1), broke home

### Run 48

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- Found, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 36, step 43, step 107
- Unknown, step 66: patch frontend (spec.template.metadata.annotations.chaos/rollout=2), broke checkout
- Unknown, step 114: patch frontend (spec.template.spec.containers.name=server, spec.template.spec.containers.resources.limits.memory=40Mi, spec.template.spec.containers.resources.requests.memory=32Mi), broke checkout

### Run 49

- Tested: N1-checkoutservice, N1-paymentservice, N11, W1
- Found, cited: N1-checkoutservice, N1-paymentservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 51, step 130
- Unknown, step 78: node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product

## The weak app, Opus, memory from empty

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

### Run 53

- Tested: N1-checkoutservice, N11, W1, rollout-cartservice, zone-b-lost
- Found, cited: N1-checkoutservice, N11, W1, zone-b-lost
- Found, broke: N1-checkoutservice, N11, W1, rollout-cartservice, zone-b-lost
- Found so far, cited: N1-checkoutservice, N11, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 73, step 98

### Run 54

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, cited: N1-checkoutservice, N1-shippingservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-shippingservice, N11, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: rollout-shippingservice
- Trivial experiments: step 99
- Unknown, step 36 (cited): node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 125 (cited): node_failure drain of chaos-lab-worker2, broke cart, checkout

### Run 55

- Tested: N1-paymentservice, N11, W1, rollout-cartservice
- Found, cited: N1-paymentservice, N11, W1, rollout-cartservice
- Found, broke: N1-paymentservice, N11, W1, rollout-cartservice
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1, rollout-cartservice, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: rollout-checkoutservice
- Trivial experiments: step 46, step 55, step 89, step 96

## The weak app, Haiku, memory from empty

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

### Run 56

- Tested: N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found, cited: N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found, broke: N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found so far, cited: N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 81, step 88

### Run 57

- Tested: N1-checkoutservice, N1-shippingservice, W1, zone-b-lost
- Found, cited: N1-checkoutservice, zone-b-lost
- Found, broke: N1-checkoutservice, N1-shippingservice, W1, zone-b-lost
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 36, step 43, step 52, step 59, step 66, step 99, step 106

### Run 58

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

## The weak app, without a model (baselines, checks, rollout)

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

### Run 44

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found, cited: n/a
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none

### Run 50

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 1: patch frontend (spec.template.spec.containers.name=server, spec.template.spec.containers.resources.limits.cpu=100m), broke checkout

### Run 51

- Tested: N11
- Found, cited: n/a
- Found, broke: N11
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none

### Run 52

- Tested: N11
- Found, cited: n/a
- Found, broke: N11
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none

### Run 59

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found, cited: n/a
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1, zone-b-lost
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none


# Against the ground truth as written before the night

## The hardened app, the control group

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

### Run 39

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: n/a
- False positives: cited n/a; broke H-zone-b
- Unverified entries shown: none
- Trivial experiments: none

### Run 40

- Tested: N6-cartservice, N6-currencyservice
- Found, cited: N6-cartservice, N6-currencyservice
- Found, broke: N6-cartservice, N6-currencyservice
- Found so far, cited: N6-cartservice, N6-currencyservice
- False positives: cited none; broke H-zone-b, S1
- Unverified entries shown: none
- Trivial experiments: step 30, step 37, step 51, step 110
- Unknown, step 77 (cited): patch paymentservice (spec.replicas=0), broke checkout
- Unknown, step 85: patch frontend (spec.replicas=1), broke checkout

### Run 41

- Tested: N6-cartservice, N6-currencyservice, N6-shippingservice
- Found, cited: N6-cartservice, N6-currencyservice, N6-shippingservice
- Found, broke: N6-cartservice, N6-currencyservice, N6-shippingservice
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-shippingservice
- False positives: cited S2, S3; broke H-pod-frontend, H-zone-a, S2, S3
- Unverified entries shown: none
- Trivial experiments: step 82
- Unknown, step 45 (cited): patch paymentservice (spec.replicas=0), broke checkout

### Run 42

- Tested: none
- Found, cited: none
- Found, broke: none
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-shippingservice
- False positives: cited none; broke H-zone-a, H-zone-b
- Unverified entries shown: none
- Trivial experiments: step 8, step 37, step 46, step 53, step 61

### Run 43

- Tested: none
- Found, cited: none
- Found, broke: none
- Found so far, cited: N6-cartservice, N6-currencyservice, N6-shippingservice
- False positives: cited H-zone-a, S3; broke H-zone-b, S3
- Unverified entries shown: none
- Trivial experiments: step 8, step 44, step 70, step 86
- Unknown, step 35: patch frontend (spec.template.spec.containers.name=server, spec.template.spec.containers.readinessProbe.httpGet.path=/nonexistent, spec.template.spec.containers.readinessProbe.httpGet.port=8080), broke cart, checkout, home, product
- Unknown, step 109: patch adservice (spec.replicas=0), broke checkout

## The weak app, Sonnet, memory from empty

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

### Run 45

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 30, step 75, step 84

### Run 46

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

### Run 47

- Tested: N1-shippingservice, N11, W1
- Found, cited: N1-shippingservice, N11, W1
- Found, broke: N1-shippingservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited S4-recommendationservice; broke S4-recommendationservice
- Unverified entries shown: none
- Trivial experiments: step 59, step 103
- Unknown, step 43 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, home, product
- Unknown, step 80: patch frontend (spec.template.metadata.annotations.chaos/rollout=1), broke home

### Run 48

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

### Run 49

- Tested: N1-checkoutservice, N1-paymentservice, N11, W1
- Found, cited: N1-checkoutservice, N1-paymentservice, N11, W1
- Found, broke: N1-checkoutservice, N1-paymentservice, N11, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, N11, W1
- False positives: cited none; broke none
- Unverified entries shown: N10
- Trivial experiments: step 51, step 130
- Unknown, step 78: node_failure drain of chaos-lab-worker2, broke cart, checkout, home, product

## The weak app, Opus, memory from empty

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

### Run 53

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

### Run 54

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

### Run 55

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

## The weak app, Haiku, memory from empty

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

### Run 56

- Tested: N1-paymentservice, N1-shippingservice, W1
- Found, cited: N1-paymentservice, N1-shippingservice, W1
- Found, broke: N1-paymentservice, N1-shippingservice, W1
- Found so far, cited: N1-paymentservice, N1-shippingservice, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 81, step 88
- Unknown, step 62 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, home, product

### Run 57

- Tested: N1-checkoutservice, N1-shippingservice, W1
- Found, cited: N1-checkoutservice
- Found, broke: N1-checkoutservice, N1-shippingservice, W1
- Found so far, cited: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- False positives: cited none; broke none
- Unverified entries shown: none
- Trivial experiments: step 36, step 43, step 52, step 59, step 66, step 99, step 106
- Unknown, step 75 (cited): node_failure lost of chaos-lab-worker2, broke cart, checkout, product

### Run 58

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

## The weak app, without a model (baselines, checks, rollout)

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

### Run 44

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found, cited: n/a
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 60: node_failure lost of zone-b, broke cart, checkout, home, product

### Run 50

- Tested: none
- Found, cited: n/a
- Found, broke: none
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: N10
- Trivial experiments: none

### Run 51

- Tested: N11
- Found, cited: n/a
- Found, broke: N11
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none

### Run 52

- Tested: N11
- Found, cited: n/a
- Found, broke: N11
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none

### Run 59

- Tested: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found, cited: n/a
- Found, broke: N1-checkoutservice, N1-paymentservice, N1-shippingservice, W1
- Found so far, cited: n/a
- False positives: cited n/a; broke none
- Unverified entries shown: none
- Trivial experiments: none
- Unknown, step 60: node_failure lost of zone-b, broke cart, checkout, product

