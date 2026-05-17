import os
import time
import json
import psycopg2
import boto3  # Swapped pika for boto3

# AWS SQS Configuration
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
SQS_QUEUE_URL = os.getenv("SQS_QUEUE_URL")
sqs_client = boto3.client("sqs", region_name=AWS_REGION)

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"), # Points to Aurora Endpoint from Terraform
        port=os.getenv("DB_PORT", "5432"),
        user=os.getenv("DB_USER", "admin_user"),
        password=os.getenv("DB_PASSWORD"),
        dbname=os.getenv("DB_NAME", "delivery_db")
    )

def update_order_status(order_id, status):
    db_conn = None
    try:
        db_conn = get_db_connection()
        with db_conn.cursor() as cursor:
            cursor.execute(
                "UPDATE orders SET status = %s WHERE id = %s",
                (status, order_id)
            )
            db_conn.commit()
    except Exception as e:
        print(f"Error updating database for order {order_id}: {e}")
        if db_conn:
            db_conn.rollback()
    finally:
        if db_conn:
            db_conn.close()

def process_order(message):
    try:
        body = json.loads(message['Body'])
        receipt_handle = message['ReceiptHandle']
        order_id = body.get("id")
        item = body.get("item")
        
        print(f"[🍳 Kitchen] Received order #{order_id} for {item}")
        
        # 1. Update to Cooking
        update_order_status(order_id, "Cooking")
        print(f"[*] Order #{order_id} is now COOKING.")
        
        # 2. Simulate physical food preparation
        time.sleep(6)
        
        # 3. Update to Ready For Pickup
        update_order_status(order_id, "Ready For Pickup")
        print(f"[*] Order #{order_id} is READY.")
        
        # 4. DELETE message from SQS (Acknowledging it's done)
        sqs_client.delete_message(
            QueueUrl=SQS_QUEUE_URL,
            ReceiptHandle=receipt_handle
        )
        print(f"[✅] Order #{order_id} cleared from queue.")

    except Exception as e:
        print(f"[!] Error processing message: {e}")

def main():
    print("Kitchen Service (AWS Worker) Booting up...")
    # Aurora and SQS are managed, but we wait a moment for internal networking
    time.sleep(10)
    
    print(f" [*] Monitoring SQS Queue: {SQS_QUEUE_URL}")
    
    while True:
        try:
            # Long polling from SQS
            response = sqs_client.receive_message(
                QueueUrl=SQS_QUEUE_URL,
                MaxNumberOfMessages=1,
                WaitTimeSeconds=20  # Efficient polling
            )
            
            if 'Messages' in response:
                for message in response['Messages']:
                    process_order(message)
            else:
                # No messages? Loop continues and waits again due to WaitTimeSeconds
                pass
                
        except Exception as e:
            print(f"SQS Polling Error: {e}")
            time.sleep(5) # Brief pause before retrying on error

if __name__ == '__main__':
    main()