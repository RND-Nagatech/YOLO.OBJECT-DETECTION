from ultralytics import YOLO
import cv2
from pymongo import MongoClient
from datetime import datetime, timezone, timedelta
import time

# ===========================
# CONFIG
# ===========================
KODE_KERANJANG = "KRJ-001"
DELAY_SECONDS = 1
REMOVE_THRESHOLD = 5
CONFIDENCE_THRESHOLD = 0.6
TARGET_CLASS = "00000001"       

# ===========================
# CONNECT MONGODB
# ===========================
client = MongoClient(
    "mongodb+srv://robbynugraha:Pr5DG8aQntBxXkHA@cluster0.qxxyqlg.mongodb.net/db_yolo?retryWrites=true&w=majority&appName=Cluster0",
    tls=True,
    tlsAllowInvalidCertificates=True
)
db = client["db_yolo"]
collection = db["tt_cart"]

# ===========================
# LOAD YOLO MODEL
# ===========================
model = YOLO("runs/detect/cart-model-offline/weights/best.pt")

# ===========================
# OPEN CAMERA
# ===========================
cap = cv2.VideoCapture(0)
last_saved_time = 0

print("Deteksi mulai... tekan 'q' untuk stop.")

while True:
    ret, frame = cap.read()
    if not ret:
        print("Frame tidak terbaca...")
        break

    results = model(frame)
    result = results[0]

    detected_count = {}

    # ===========================
    # FILTER PREDIKSI
    # ===========================
    for box in result.boxes:
        conf = float(box.conf[0])
        if conf < CONFIDENCE_THRESHOLD:
            continue  # 🔥 skip prediksi jelek

        cls_id = int(box.cls[0])
        cls_name = result.names[cls_id]

        # Fokus ke class tertentu (opsional)
        if cls_name != TARGET_CLASS:
            continue  # 🔥 skip class lain

        x1, y1, x2, y2 = box.xyxy[0].tolist()
        x1, y1, x2, y2 = map(int, [x1, y1, x2, y2])

        # Tambah count
        detected_count[cls_name] = detected_count.get(cls_name, 0) + 1

        # Draw bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(frame, f"{cls_name} {conf*100:.1f}%", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    # ===========================
    # UPDATE DATABASE
    # ===========================
    current_time = time.time()
    utc_now = datetime.now(timezone.utc)

    if current_time - last_saved_time >= DELAY_SECONDS:

        # Insert / Update item
        for item, qty in detected_count.items():

            collection.update_one(
                {"item": item, "kode_keranjang": KODE_KERANJANG},
                {
                    "$setOnInsert": {
                        "quantity": qty,
                        "kode_keranjang": KODE_KERANJANG,
                        "last_seen": utc_now
                    }
                },
                upsert=True
            )

            collection.update_one(
                {"item": item, "kode_keranjang": KODE_KERANJANG},
                {"$set": {"quantity": qty, "last_seen": utc_now}}
            )

        # Delete expired items
        threshold_time = utc_now - timedelta(seconds=REMOVE_THRESHOLD)
        collection.delete_many({
            "last_seen": {"$lt": threshold_time},
            "kode_keranjang": KODE_KERANJANG
        })

        last_saved_time = current_time

    # ===========================
    # TAMPILKAN DI FRAME
    # ===========================
    y0 = 30
    for i, (item, qty) in enumerate(detected_count.items()):
        cv2.putText(frame, f"{item} x{qty}", (10, y0 + i * 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)

    # TAMPILKAN VIDEO
    cv2.imshow("KRJ-001", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
