# Event-Driven Food Delivery Application

Welcome to the Event-Driven Food Delivery Application! This project demonstrates a decoupled microservice architecture using **Docker Compose**, **Python (FastAPI)**, **RabbitMQ**, and **PostgreSQL**.

## 🏗 Architecture Overview

The system is split into four distinct layers:

1. **Presentation Tier (Frontend)**
2. **Application Tier (Order Service)**
3. **Background Worker Tier (Kitchen Service)**
4. **Data & Message Broker Layer (PostgreSQL & RabbitMQ)**

### 1. Presentation Tier (`frontend/`)
- **Tech Stack**: HTML, CSS (Vanilla), Vanilla JavaScript, Nginx.
- **How it works**: 
  - Provides a sleek, modern UI for customers to place food orders.
  - Features a **Live Kitchen Dashboard** that polls the backend API every 3 seconds to fetch the latest status of all orders.
  - When an order is submitted, it securely sends a JSON payload to the `order-service` via a `POST` request.

### 2. Application Tier (`order-service/`)
- **Tech Stack**: Python, FastAPI, Uvicorn, psycopg2, Pika.
- **How it works**:
  - Exposes synchronous REST API endpoints:
    - `POST /api/orders`: Accepts incoming orders. It immediately inserts the new order into PostgreSQL with a status of **"Pending"**. Then, it publishes an event message (containing the order details) to **RabbitMQ**. Finally, it returns a `201 Created` response to the frontend instantly, without waiting for the kitchen to cook the food.
    - `GET /api/orders`: Retrieves the current list of all orders and their real-time statuses from PostgreSQL.

### 3. Background Worker Tier (`kitchen-service/`)
- **Tech Stack**: Python, Pika, psycopg2.
- **How it works**:
  - This service runs continuously in the background and has no exposed web ports.
  - It maintains a constant connection to RabbitMQ, listening to the `order_queue`.
  - When a new order event is received, it:
    1. Updates the PostgreSQL database status to **"Cooking"**.
    2. Simulates physical food preparation by blocking for 6 seconds.
    3. Updates the database status to **"Ready For Pickup"**.
    4. Acknowledges the message so RabbitMQ removes it from the queue safely.

### 4. Data & Message Broker Layer
- **PostgreSQL**: Acts as the single source of truth for the system's state. Stores the `orders` table.
- **RabbitMQ**: Acts as the message broker. It handles the asynchronous event queue, ensuring that if 1,000 orders come in at once, they are safely queued up and processed by the kitchen service one at a time without dropping data or overwhelming the backend.

---

## 🚀 How to Run the Application

This entire infrastructure is containerized using Docker Compose. 

### Prerequisites
Make sure you have **Docker** and **Docker Compose** installed and running on your local machine.

### Startup Instructions
1. Open your terminal and navigate into the `food-delivery-app` directory:
   ```bash
   cd food-delivery-app
   ```
2. Build and boot the microservices in detached mode:
   ```bash
   docker compose up --build -d
   ```

### Accessing the System
- **Frontend UI**: Open your web browser and go to [http://localhost:8080](http://localhost:8080).
- **Order Service API**: Available at `http://localhost:5001/api/orders`.
- **RabbitMQ Management UI**: Available at [http://localhost:15672](http://localhost:15672) (Username: `guest`, Password: `guest`).

### Stopping the System
To shut down the containers gracefully, run:
```bash
docker compose down
```
