# Online Boutique: architecture

Online Boutique is a web shop. Customers browse products, fill a cart and place an order.

## Services

- `frontend` serves every page and calls the other services over gRPC.
- `productcatalogservice` holds the products, `currencyservice` converts prices, `cartservice` keeps the carts in `redis-cart`.
- `checkoutservice` places an order. It calls the cart, catalog, currency, shipping, payment and email services.
- `recommendationservice` and `adservice` add recommendations and ads to the pages.

## Placing an order

An order is placed when the payment is charged and the shipment is booked. The confirmation email is sent afterwards and is not part of the order: when `emailservice` is down, customers can still check out as usual, and only the email is missing.

## State

Carts are the only state in the cluster. `redis-cart` keeps them in memory, so a restart of it empties every cart. It must not be restarted during opening hours.
