import os
import time
import json
import psycopg2
import pika

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "database"),
        port=os.getenv("DB_PORT", "5432"),
        user=os.getenv("DB_USER", "admin_user"),
        password=os.getenv("DB_PASSWORD", "secure_password_99"),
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

def callback(ch, method, properties, body):
    try:
        payload = json.loads(body)
        order_id = payload.get("id")
        item = payload.get("item")
        
        print(f"[x] Received order #{order_id} for {item}")
        
        # 1. Instantly update to Cooking
        print(f"[*] Updating order #{order_id} status to 'Cooking'...")
        update_order_status(order_id, "Cooking")
        
        # 2. Simulate physical food preparation
        print(f"[*] Preparing food for order #{order_id}... (6 seconds)")
        time.sleep(6)
        
        # 3. Update to Ready For Pickup
        print(f"[*] Updating order #{order_id} status to 'Ready For Pickup'...")
        update_order_status(order_id, "Ready For Pickup")
        print(f"[x] Order #{order_id} is completed.")
        
        # 4. Acknowledge message
        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        print(f"[!] Error processing message: {e}")
        # In a real app, you might want to reject/requeue on specific failures

def main():
    print("Kitchen Service Booting up...")
    print("Sleeping for 12 seconds to wait for RabbitMQ/Postgres...")
    time.sleep(12)
    
    # Setup RabbitMQ Connection
    print("Connecting to RabbitMQ...")
    credentials = pika.PlainCredentials(
        os.getenv("RABBITMQ_USER", "guest"),
        os.getenv("RABBITMQ_PASSWORD", "guest")
    )
    parameters = pika.ConnectionParameters(
        host=os.getenv("RABBITMQ_HOST", "rabbitmq"),
        port=int(os.getenv("RABBITMQ_PORT", "5672")),
        credentials=credentials
    )
    
    # Try connecting with basic retry
    for _ in range(5):
        try:
            rmq_conn = pika.BlockingConnection(parameters)
            break
        except pika.exceptions.AMQPConnectionError:
            print("RabbitMQ not ready. Retrying in 5 seconds...")
            time.sleep(5)
    else:
        raise Exception("Could not connect to RabbitMQ.")

    channel = rmq_conn.channel()
    channel.queue_declare(queue='order_queue', durable=True)
    
    # Ensures fair dispatching (one message at a time to the worker)
    channel.basic_qos(prefetch_count=1)
    
    channel.basic_consume(queue='order_queue', on_message_callback=callback)
    
    print(" [*] Waiting for orders. To exit press CTRL+C")
    channel.start_consuming()

if __name__ == '__main__':
    main()
