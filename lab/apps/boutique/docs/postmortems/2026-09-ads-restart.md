# Postmortem: product pages failed while the ad service restarted

## What happened

The only `adservice` pod was evicted when its node ran low on memory. Until the new pod was ready, the home page and the product pages returned errors to customers.

## Cause

`frontend` treated a missing ad as an error of the whole page.

## Fix

`frontend` now renders the page without an ad when `adservice` does not answer. Losing the `adservice` pod should no longer be visible to customers.
