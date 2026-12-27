# Architecture

The React interface calls FastAPI REST routes through the Vite development proxy. The routes and the MCP adapter call the shared commerce module. Gemini uses the same tool functions for catalog lookup and cart operations. MCP uses the official SDK's Streamable HTTP application mounted at `/mcp`.

## Data and ordering

SQLAlchemy manages SQLite connections. The catalog stores original restaurant and dish records, with a restaurant ID on each dish. The local profile, cart quantities, order previews and orders are stored in separate tables. Order items are captured in the order snapshot.

Adding a dish checks its restaurant's availability, the profile's diet and listed allergens, the restaurant grouping and the cart budget. A preview captures the full cart and delivery estimate. Placement checks the current snapshot against the preview, then creates an order and clears the cart. A time-based simulator derives status from the order creation time.

Delivery time combines preparation time with Haversine distance at an assumed travel speed when coordinates are supplied. Without coordinates, the estimate uses a 15-minute travel allowance.

## Assistant flow

Gemini receives the conversation and tool descriptions. The adapter executes supported shared operations and returns their results to the model. Tool traces reflect actual calls. The model can prepare a preview, which opens the cart drawer for confirmation. The model cannot place the order through the web chat adapter.

Catalog descriptions are treated as data. Dietary and budget rules live in the commerce module. The current application uses a single local profile and does not implement account authentication or multi-user isolation. MCP and REST should be used only on the local machine.
