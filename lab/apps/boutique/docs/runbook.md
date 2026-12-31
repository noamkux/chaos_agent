# Online Boutique: runbook

## Restarting a service

Restart one service at a time with `kubectl rollout restart` and wait until its pods are ready before the next one.

`emailservice` can be restarted at any hour. Losing its pod for the few seconds a new one needs does not affect customers who are checking out.

## Checkout is failing

1. Look at the logs of `checkoutservice`: the error names the service that did not answer.
2. Check that service's pods and events.
3. If it is `paymentservice`, tell the payments team before restarting anything.

## Emptied carts

If customers report empty carts, check when the `redis-cart` pod started. The carts cannot be recovered.
