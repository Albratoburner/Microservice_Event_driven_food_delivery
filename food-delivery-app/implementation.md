# Event-Driven Food Delivery System: Implementation Details

This document provides a comprehensive, deep-dive explanation into the architecture, design decisions, and implementation details of the Event-Driven Food Delivery Application.

---

## 1. System Architecture

The application relies on a **Decoupled Microservice Architecture** orchestrated entirely by Docker Compose. 

By separating the synchronous web traffic (users placing orders) from the asynchronous background processing (the kitchen cooking the food), the system can scale effortlessly. If 1,000 users place an order at the exact same second, the frontend and API will instantly return success messages, while the Kitchen Service processes them one-by-one from a message queue, preventing server crashes or database locking.

### Technology Stack
*   **Frontend**: Vanilla HTML/CSS/JS, served by Nginx.
*   **Order Service (API)**: Python, FastAPI, Uvicorn.
*   **Kitchen Service (Worker)**: Python (Headless script).
*   **Database**: PostgreSQL.
*   **Message Broker**: RabbitMQ.

---

## 2. Component Deep Dive

### A. Data Layer (PostgreSQL)
The PostgreSQL database acts as the single source of truth for the state of the application. 
*   **Schema**:
    *   `id` (SERIAL PRIMARY KEY): Unique ID for the specific food item.
    *   `item` (VARCHAR): Name of the food (e.g., Burger).
    *   `quantity` (INT): Number of items ordered.
    *   `status` (VARCHAR): Tracks the real-time state (`Pending`, `Cooking`, `Ready For Pickup`).
    *   `batch_id` (VARCHAR): Groups multiple distinct items into a single bulk order.
    *   `customer_name` (VARCHAR): The name of the customer who placed the order.
    *   `customer_phone` (VARCHAR): The customer's contact number.
*   **Migration**: The FastAPI startup script automatically runs `ALTER TABLE` commands to ensure these columns exist, seamlessly migrating older legacy structures to the new Bulk Order format without data loss.

### B. Message Broker Layer (RabbitMQ)
RabbitMQ facilitates communication between the Order Service and the Kitchen Service.
*   **Queue**: Uses a single durable queue named `order_queue`.
*   **Delivery Mode**: Messages are published using `PERSISTENT_DELIVERY_MODE`. This guarantees that if the RabbitMQ container crashes, the queued messages are saved to disk and will survive the restart.

### C. Application Tier (Order Service)
The Order Service handles all inbound synchronous HTTP traffic from the customer.
*   **POST `/api/orders`**: 
    1. Validates the incoming JSON payload using Pydantic.
    2. Opens a database connection and inserts a new row into PostgreSQL with the status `"Pending"`.
    3. Retrieves the auto-generated `id`.
    4. Serializes the payload (Item, Quantity, ID) and pushes it onto the RabbitMQ `order_queue`.
    5. Returns a `201 Created` HTTP response immediately.
*   **GET `/api/orders`**:
    1. Queries the database to retrieve all orders (fetching name, batch ID, status, etc.).
    2. Returns the array to the frontend for the Live Dashboard.

### D. Background Worker Tier (Kitchen Service)
The Kitchen Service simulates physical food preparation. It does not have an exposed web port.
*   **Startup Delay**: Blocks execution for 10-12 seconds on boot to guarantee RabbitMQ and PostgreSQL are fully initialized first.
*   **Event Loop**: Constantly listens to the `order_queue`.
*   **Processing Logic**:
    1. Consumes an event from the queue.
    2. Updates the PostgreSQL database row to `"Cooking"`.
    3. Triggers `time.sleep(6)` to simulate physical food preparation time.
    4. Updates the PostgreSQL database row to `"Ready For Pickup"`.
    5. Issues a manual `basic_ack` to RabbitMQ to permanently remove the event from the queue.

### E. Presentation Tier (Frontend)
The frontend is split into two distinct portals to serve two different user roles:
1.  **Order Portal (`index.html` & `order.js`)**: 
    *   Customer-facing interface.
    *   Allows users to dynamically generate multiple input rows to order multiple items at once (a "Cart").
    *   When submitted, `order.js` generates a unique `batch_id` (e.g., `BATCH-1718293049`). It iterates over the cart and executes `Promise.all` to fire multiple concurrent POST requests to the Order Service, ensuring every item shares the exact same `batch_id` and customer info.
2.  **Live View Portal (`dashboard.html` & `dashboard.js`)**:
    *   Staff-facing kitchen monitor.
    *   Executes a polling loop every 2 seconds to fetch `GET /api/orders`.
    *   Parses the returned array and logically **groups the array by `batch_id`**.
    *   Renders a parent "Batch Card" containing the customer's name and phone number, and dynamically renders the child item cards inside it, reflecting their live statuses via glowing CSS animations.

---

## 3. Step-By-Step Data Flow

1.  **Placement**: Customer "Bob" goes to `index.html`, inputs his name and phone number, adds 1 Pizza and 1 Coke to his cart, and hits Submit.
2.  **Dispatch**: The frontend JS generates `BATCH-12345`. It sends two concurrent POST requests to the Order Service.
3.  **Persistence**: The Order Service writes the Pizza (Row ID: 1) and Coke (Row ID: 2) to the PostgreSQL database. Both rows are marked as `Pending` and share `BATCH-12345`.
4.  **Broker Queue**: The Order Service drops two separate events into RabbitMQ.
5.  **Kitchen (Item 1)**: The Kitchen Service pulls Event 1 (Pizza). It updates Row 1 to `Cooking`. Bob looks at `dashboard.html` and sees the Pizza badge turn orange and spin. The Kitchen Service sleeps for 6 seconds. It updates Row 1 to `Ready For Pickup`.
6.  **Kitchen (Item 2)**: The Kitchen Service immediately pulls Event 2 (Coke). It updates Row 2 to `Cooking`. It sleeps for 6 seconds. It updates Row 2 to `Ready For Pickup`.
7.  **Completion**: Bob sees on his grouped Batch Card that both the Pizza and the Coke are now green and ready!
