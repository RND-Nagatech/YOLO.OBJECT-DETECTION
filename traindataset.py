from ultralytics import YOLO

model = YOLO("yolov8n.pt")
model.train(
    data="CART DATASET.v3-testing.yolov8/data.yaml",
    epochs=50,
    imgsz=640,
    batch=4,
    name="cart-model-offline"
)
