import os
import time
import json
import psycopg2
import boto3  # Swapped pika for boto3
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Order Service - AWS Production")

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

# AWS SQS Client Configuration
# Boto3 automatically finds credentials from the ECS Task Role
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
SQS_QUEUE_URL = os.getenv("SQS_QUEUE_URL")
sqs_client = boto3.client("sqs", region_name=AWS_REGION)

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"), # Points to Aurora Endpoint
        port=os.getenv("DB_PORT", "5432"),
        user=os.getenv("DB_USER", "admin_user"),
        password=os.getenv("DB_PASSWORD"),
        dbname=os.getenv("DB_NAME", "delivery_db")
    )

@app.on_event("startup")
def startup_event():
    max_retries = 15 # Increased for Aurora warm-up
    retries = 0
    db_conn = None
    
    while retries < max_retries:
        try:
            db_conn = get_db_connection()
            break
        except psycopg2.OperationalError:
            retries += 1
            print(f"Aurora not ready... ({retries}/{max_retries})")
            time.sleep(10)
            
    if not db_conn:
        raise Exception("Failed to connect to Aurora.")
        
    try:
        with db_conn.cursor() as cursor:
            # Table & Migration Logic
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    id SERIAL PRIMARY KEY,
                    item VARCHAR NOT NULL,
                    quantity INT NOT NULL,
                    status VARCHAR DEFAULT 'Pending',
                    batch_id VARCHAR DEFAULT 'legacy',
                    customer_name VARCHAR DEFAULT 'Unknown',
                    customer_phone VARCHAR DEFAULT 'Unknown'
                )
            """)
            db_conn.commit()
    finally:
        db_conn.close()

@app.post("/api/orders", status_code=status.HTTP_201_CREATED)
def create_order(order: OrderCreate):
    db_conn = None
    try:
        # 1. Insert into Aurora PostgreSQL
        db_conn = get_db_connection()
        with db_conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO orders (item, quantity, status, batch_id, customer_name, customer_phone) VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                (order.item, order.quantity, 'Pending', order.batch_id, order.customer_name, order.customer_phone)
            )
            order_id = cursor.fetchone()[0]
            db_conn.commit()
            
        # 2. Publish to Amazon SQS
        payload = {
            "id": order_id,
            "item": order.item,
            "quantity": order.quantity
        }
        
        sqs_client.send_message(
            QueueUrl=SQS_QUEUE_URL,
            MessageBody=json.dumps(payload)
        )
        
        return {"message": "Order created & SQS event sent", "id": order_id}
        
    except Exception as e:
        if db_conn: db_conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db_conn: db_conn.close()

@app.get("/api/orders")
def get_orders():
    db_conn = None
    try:
        db_conn = get_db_connection()
        with db_conn.cursor() as cursor:
            cursor.execute("SELECT id, item, quantity, status, batch_id, customer_name, customer_phone FROM orders ORDER BY id DESC")
            rows = cursor.fetchall()
            return [
                {"id": r[0], "item": r[1], "quantity": r[2], "status": r[3], "batch_id": r[4], "customer_name": r[5], "customer_phone": r[6]}
                for r in rows
            ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if db_conn: db_conn.close()