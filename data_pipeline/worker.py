import os
import json
import time
import redis
import requests
import csv

# Read Docker environment variables
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_KEY = os.getenv("REDIS_KEY", "cowrie")
API_URL = os.getenv("API_URL", "http://api_service:8000/predict")

CSV_FILE_PATH = "/app/data/dataset_attacks.csv"

os.makedirs(os.path.dirname(CSV_FILE_PATH), exist_ok=True)

if not os.path.isfile(CSV_FILE_PATH):
    with open(CSV_FILE_PATH, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(["timestamp", "attacker_ip", "command", "ai_category", "confidence"])
    print(f"📄 Create new CSV File: {CSV_FILE_PATH}")


print("Worker started. Waiting for logs from Redis...")

try:
    redis_client = redis.Redis(
        host=REDIS_HOST, 
        port=6379, 
        db=0,
        decode_responses=True,
        socket_timeout=5,
        retry_on_timeout=True,
        health_check_interval=2
    )
    redis_client.ping()
    print("Successfully connected to Redis!")
except Exception as error:
    print(f"Redis connection error: {error}")
    exit(1)

while True:
    try:
        # BLPOP blocks until a new item is available,
        # avoiding unnecessary CPU usage.
        # Returns a tuple: (key_name, value)
        data = redis_client.blpop(REDIS_KEY, timeout=0)

        if data:
            raw_log = data[1]
            log_data = json.loads(raw_log)

            # Process only command input events,
            # ignoring logins, disconnects, etc.
            if log_data.get("eventid") == "cowrie.command.input":
                command = log_data.get("input", "")
                attacker_ip = log_data.get("src_ip", "Unknown")
                timestamp = log_data.get("timestamp", "")

                print(
                    f"Processing command '{command}' "
                    f"from IP {attacker_ip}"
                )

                # Send the command to the FastAPI microservice
                payload = {"command": command}

                try:
                    response = requests.post(
                        API_URL,
                        json=payload,
                        timeout=5
                    )

                    if response.status_code == 200:
                        ai_result = response.json()

                        category = ai_result.get("category")
                        confidence = ai_result.get("confidence", 0.0)

                        print(
                            f"[ALERT] IP: {attacker_ip} | "
                            f"Command: {command} | "
                            f"AI Classification: {category} "
                            f"({confidence * 100:.1f}%)"
                        )

                        try:
                            with open(CSV_FILE_PATH, mode='a', newline='', encoding='utf-8') as file:
                                writer = csv.writer(file)
                                writer.writerow([timestamp, attacker_ip, command, category, round(confidence, 4)])
                        except Exception as e:
                            print(f"Error writing CSV: {e}")

                    else:
                        print(
                            f"API error "
                            f"(HTTP {response.status_code}): "
                            f"{response.text}"
                        )

                except requests.exceptions.RequestException as error:
                    print(
                        f"Unable to reach the API service: {error}"
                    )

    except Exception as error:
        print(f"Worker loop error: {error}")
        time.sleep(2)