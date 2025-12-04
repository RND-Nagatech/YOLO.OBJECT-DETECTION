# YOLO Cart Detection & Training

Proyek ini mendeteksi objek keranjang (class: `00000001`) dari kamera menggunakan YOLOv8, menulis hasil deteksi ke MongoDB, dan menyertakan skrip untuk melatih model menggunakan dataset Roboflow.

## Fitur
- Deteksi realtime dari webcam (`cv2.VideoCapture(0)`).
- Filter confidence deteksi dan fokus pada class tertentu.
- Simpan jumlah objek terdeteksi per keranjang ke MongoDB dengan TTL sederhana berbasis waktu terakhir terlihat.
- Skrip training model YOLOv8 dari dataset pada folder `CART DATASET.v3-testing.yolov8/`.

## Struktur Proyek
```
YOLO/
├─ main.py                       # Deteksi + update MongoDB dari webcam
├─ traindataset.py               # Training model YOLOv8 menggunakan dataset
├─ yolov8n.pt                    # Model dasar YOLOv8n (pretrained)
├─ CART DATASET.v3-testing.yolov8/
│  ├─ data.yaml                  # Konfigurasi dataset (nc: 1, names: ['00000001'])
│  ├─ train/valid/test           # Gambar dan label YOLO
└─ runs/detect/cart-model-offline/weights/
   ├─ best.pt                    # Bobot terbaik hasil training
   └─ last.pt                    # Bobot terakhir hasil training
```

## Kebutuhan
- Python 3.9 – 3.11 (disarankan 3.10+)
- macOS (zsh)
- Paket Python:
  - ultralytics
  - opencv-python
  - pymongo
  - torch (akan terpasang otomatis via ultralytics; atau pasang manual bila perlu)

## Instalasi Cepat
Disarankan membuat virtual environment agar terisolasi.

```zsh
# 1) Buat dan aktifkan virtual env
python3 -m venv .venv
source .venv/bin/activate

# 2) Pasang dependensi inti
pip install --upgrade pip
pip install ultralytics opencv-python pymongo

# Opsional (Apple Silicon/Mac):
# pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
```

> Catatan: ultralytics biasanya akan mengunduh Torch yang sesuai otomatis. Jika terkendala, pasang Torch manual sesuai platform.

## Dataset
- Dataset sudah disertakan pada `CART DATASET.v3-testing.yolov8/`.
- `data.yaml` menunjukkan konfigurasi berikut:
  - `nc: 1`
  - `names: ['00000001']`
- Pastikan path `data.yaml` di `traindataset.py` sesuai lokasi di mesin Anda.

## Training Model
Skrip training tersedia di `traindataset.py` dan akan menulis hasil ke folder `runs/detect/cart-model-offline/`.

```zsh
# Dari folder proyek
source .venv/bin/activate
python traindataset.py
```
Parameter default (dalam `traindataset.py`):
- Base model: `yolov8n.pt`
- Data: `CART DATASET.v3-testing.yolov8/data.yaml`
- Epochs: `50`
- Image size: `640`
- Batch: `4`
- Run name: `cart-model-offline`

Hasil bobot terbaik akan berada di:
```
runs/detect/cart-model-offline/weights/best.pt
```
Anda bisa mengganti path bobot pada `main.py` jika lokasi berbeda.

## Deteksi Realtime + MongoDB
Deteksi realtime dilakukan oleh `main.py`. Skrip ini:
- Memuat model YOLO dari `runs/detect/cart-model-offline/weights/best.pt`.
- Membuka kamera default (`index 0`).
- Mendeteksi hanya class `TARGET_CLASS` (default: `00000001`) dengan `CONFIDENCE_THRESHOLD` default `0.6`.
- Menyimpan jumlah objek per `KODE_KERANJANG` ke MongoDB, dengan penghapusan otomatis item yang tidak terlihat lagi selama `REMOVE_THRESHOLD` detik.

### Konfigurasi Penting (main.py)
- `KODE_KERANJANG`: Kode identifikasi keranjang, default `KRJ-001`.
- `CONFIDENCE_THRESHOLD`: Ambang minimal keyakinan deteksi (0–1), default `0.6`.
- `TARGET_CLASS`: Class yang difokuskan, default `"00000001"` (sesuai `data.yaml`).
- `REMOVE_THRESHOLD`: Hapus item yang tidak terlihat lagi setelah N detik, default `5`.
- `MONGODB_URI`: Terdapat langsung di kode (disarankan dipindahkan ke environment variable; lihat bagian Keamanan).
- `MODEL PATH`: `runs/detect/cart-model-offline/weights/best.pt`.

### Menjalankan Deteksi
```zsh
source .venv/bin/activate
python main.py
```
Kontrol:
- Tekan `q` pada jendela video untuk menghentikan proses.

### Skema Data di MongoDB
- Database: `db_yolo`
- Koleksi: `tt_cart`
- Contoh dokumen:
```json
{
  "item": "00000001",
  "quantity": 3,
  "kode_keranjang": "KRJ-001",
  "last_seen": "2025-12-05T10:15:30.123Z"
}
```
Perilaku penyimpanan:
- Upsert per kombinasi (`item`, `kode_keranjang`).
- Setiap `DELAY_SECONDS` (default: 1 detik), jumlah (`quantity`) dan `last_seen` diperbarui.
- Dokumen yang `last_seen` lebih lama dari `REMOVE_THRESHOLD` detik akan dihapus (dianggap tidak terlihat lagi).

## Keamanan & Konfigurasi Environment
Untuk keamanan, disarankan menyimpan URI MongoDB sebagai environment variable dan tidak hard-code di source code.

1) Simpan URI ke variabel environment (zsh):
```zsh
export MONGODB_URI="mongodb+srv://<user>:<pass>@<host>/<db>?retryWrites=true&w=majority"
```
2) Ubah potongan koneksi di `main.py` (opsional perbaikan):
```python
import os
from pymongo import MongoClient

client = MongoClient(
    os.environ["MONGODB_URI"],
    tls=True,
    tlsAllowInvalidCertificates=True,
)
```

## Penyesuaian Lainnya
- Ganti `TARGET_CLASS` jika dataset Anda memiliki beberapa kelas.
- Atur `cv2.VideoCapture(0)` ke index lain bila kamera tidak pada index 0.
- Jika bobot model berbeda, sesuaikan path pada:
  ```python
  model = YOLO("runs/detect/cart-model-offline/weights/best.pt")
  ```

## Troubleshooting
- Kamera tidak muncul / jendela hitam:
  - Pastikan aplikasi Terminal/VS Code diizinkan akses kamera di System Settings > Privacy & Security > Camera.
  - Coba ganti index kamera: `cv2.VideoCapture(1)` atau `2`.
- ImportError/Torch error:
  - `pip install --upgrade pip`
  - `pip install ultralytics opencv-python pymongo`
  - Pasang Torch manual sesuai platform jika perlu (lihat bagian Instalasi).
- Performa lambat di Mac:
  - Pastikan menggunakan Python build terbaru.
  - Aktifkan fallback MPS bila perlu: `export PYTORCH_ENABLE_MPS_FALLBACK=1`.
- Tidak ada data tersimpan di MongoDB:
  - Cek `MONGODB_URI`, konektivitas jaringan, serta nama database/koleksi.
  - Pastikan objek benar-benar terdeteksi (cek bounding box di jendela video).

## Langkah Step-by-Step (Ringkas)
1. Buat dan aktifkan virtualenv.
2. Install dependensi (`ultralytics`, `opencv-python`, `pymongo`).
3. (Opsional) Latih model: `python traindataset.py`.
4. Pastikan bobot `best.pt` tersedia dan path di `main.py` benar.
5. Siapkan `MONGODB_URI` (sebaiknya via environment variable).
6. Jalankan deteksi: `python main.py`.
7. Tekan `q` untuk berhenti; cek hasil di MongoDB `db_yolo.tt_cart`.

## Lisensi Dataset
Dataset pada folder Roboflow menampilkan lisensi `CC BY 4.0` (lihat `data.yaml`). Pastikan penggunaan sesuai ketentuan lisensi.

---
Jika Anda ingin, saya bisa mengubah `main.py` agar membaca `MONGODB_URI` dari environment variable dan menambahkan `requirements.txt` untuk instalasi yang lebih mudah. Silakan beri tahu.
