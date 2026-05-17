import os
import time
import json
import psycopg2
import pika
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Order Service")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Schema
class OrderCreate(BaseModel):
    item: str
    quantity: int
    customer_name: str = "Unknown"
    customer_phone: str = "Unknown"
    batch_id: str = "legacy"

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "database"),
        port=os.getenv("DB_PORT", "5432"),
        user=os.getenv("DB_USER", "admin_user"),
        password=os.getenv("DB_PASSWORD", "secure_password_99"),
        dbname=os.getenv("DB_NAME", "delivery_db")
    )

def get_rabbitmq_connection():
    credentials = pika.PlainCredentials(
        os.getenv("RABBITMQ_USER", "guest"),
        os.getenv("RABBITMQ_PASSWORD", "guest")
    )
    parameters = pika.ConnectionParameters(
        host=os.getenv("RABBITMQ_HOST", "rabbitmq"),
        port=int(os.getenv("RABBITMQ_PORT", "5672")),
        credentials=credentials
    )
    return pika.BlockingConnection(parameters)

@app.on_event("startup")
def startup_event():
    # Database connection retry loop
    max_retries = 10
    retries = 0
    db_conn = None
    
    while retries < max_retries:
        try:
            db_conn = get_db_connection()
            break
        except psycopg2.OperationalError as e:
            retries += 1
            print(f"Database not ready. Retrying in 5 seconds... ({retries}/{max_retries})")
            time.sleep(5)
            
    if not db_conn:
        raise Exception("Could not connect to the database after 10 retries.")
        
    print("Successfully connected to the database.")
    
    # Create orders table if it doesn't exist
    try:
        with db_conn.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id SERIAL PRIMARY KEY,
                    item VARCHAR NOT NULL,
                    quantity INT NOT NULL,
                    status VARCHAR DEFAULT 'Pending'
                )
            """)
            db_conn.commit()
            print("Orders table verified/created.")
            
            try:
                cursor.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS batch_id VARCHAR DEFAULT 'legacy'")
                cursor.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS customer_name VARCHAR DEFAULT 'Unknown'")
                cursor.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS customer_phone VARCHAR DEFAULT 'Unknown'")
                db_conn.commit()
                print("Database schema migrated for Bulk Orders.")
            except Exception as e:
                db_conn.rollback()
                print(f"Migration error: {e}")
    except Exception as e:
        db_conn.rollback()
        raise e
    finally:
        db_conn.close()

@app.post("/api/orders", status_code=status.HTTP_201_CREATED)
def create_order(order: OrderCreate):
    db_conn = None
    rmq_conn = None
    try:
        # Insert into database
        db_conn = get_db_connection()
        with db_conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO orders (item, quantity, status, batch_id, customer_name, customer_phone) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                (order.item, order.quantity, 'Pending', order.batch_id, order.customer_name, order.customer_phone)
            )
            order_id = cursor.fetchone()[0]
            db_conn.commit()
            
        # Publish to RabbitMQ
        rmq_conn = get_rabbitmq_connection()
        channel = rmq_conn.channel()
        channel.queue_declare(queue='order_queue', durable=True)
        
        payload = {
            "id": order_id,
            "item": order.item,
            "quantity": order.quantity
        }
        
        channel.basic_publish(
            exchange='',
            routing_key='order_queue',
            body=json.dumps(payload),
            properties=pika.BasicProperties(
                delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE
            )
        )
        
        return {
            "message": "Order created successfully",
            "order": {
                "id": order_id,
                "item": order.item,
                "quantity": order.quantity,
                "status": "Pending",
                "batch_id": order.batch_id,
                "customer_name": order.customer_name,
                "customer_phone": order.customer_phone
            }
        }
    except Exception as e:
        if db_conn:
            db_conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db_conn:
            db_conn.close()
        if rmq_conn:
            rmq_conn.close()

@app.get("/api/orders")
def get_orders():
    db_conn = None
    try:
        db_conn = get_db_connection()
        with db_conn.cursor() as cursor:
            cursor.execute("SELECT id, item, quantity, status, batch_id, customer_name, customer_phone FROM orders ORDER BY id DESC")
            rows = cursor.fetchall()
            
            orders = [
                {
                    "id": row[0],
                    "item": row[1],
                    "quantity": row[2],
                    "status": row[3],
                    "batch_id": row[4],
                    "customer_name": row[5],
                    "customer_phone": row[6]
                }
                for row in rows
            ]
            return orders
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db_conn:
            db_conn.close()
