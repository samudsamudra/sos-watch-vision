# SOS Watch — bahan presentasi teknis

## 1. Masalah dan tujuan

- Kamera menangkap orang yang memberi sinyal secara visual.
- Target eksperimen adalah mendeteksi lambaian dari jarak hingga 8 meter dan menyorot orang untuk verifikasi operator.
- Ukur keberhasilan per rangkaian gestur, bukan hanya jumlah kotak yang terdeteksi.

## 2. Pipeline utama Windows

Kamera → OpenCV → YOLO26n Body Pose → ByteTrack → validasi tubuh → pengenalan lambaian → dashboard.

- YOLO menghasilkan kotak orang dan 17 titik tubuh. ByteTrack menghubungkan deteksi antar-frame.
- Filter kepala, bahu, dan torso mengurangi kotak palsu yang hanya berisi lengan. Filter bisa melewatkan tubuh yang tertutup sebagian.
- Logika gestur memakai bahu, siku, dan pergelangan, dengan perpindahan dinormalisasi terhadap panjang lengan.
- Kotak kuning menandai lengan terangkat. L2 menampilkan kandidat merah. L4 meminta verifikasi operator.

## 3. Keputusan arsitektur

| Jalur | Teknologi | Keputusan |
| --- | --- | --- |
| Windows utama | YOLO tubuh dan ByteTrack | Jalur lambaian dengan satu model. |
| HTS eksperimen | YOLO tubuh dan YOLO Hand Pose 21 titik | Empat jari buka–kepal–buka. Dua model menambah biaya inferensi dan memerlukan detail jari. |
| Drone | Controller HDMI OUT → capture card USB → PC | Proyek terpisah. Preview diuji melalui kode tanpa memuat YOLO. Uji perangkat fisik masih diperlukan. |
| Android preview | CameraX dan ONNX Runtime | Model lokal. ID dipasangkan lewat tumpang tindih kotak. |
| Web prototipe | Kamera browser dan model berbasis browser | Jalur terpisah dari executable Windows. |

## 4. Validasi dan keterbatasan

- Simulasi memeriksa penolakan lengan saja dan transisi kandidat lambaian.
- Build portable memverifikasi model dapat dimuat dan menjalankan inferensi CPU dari hasil ekstraksi ZIP.
- Untuk validasi lapangan, rekam beberapa orang, pencahayaan, sudut, dan jarak pada kamera target. Sertakan gerakan biasa yang mirip lambaian SOS.
- Laporkan recall per gestur, kandidat palsu per jam, waktu ke L2/L4, FPS, dan p95 latency. Belum ada angka lapangan terverifikasi pada 8 meter.

## 5. Distribusi dan prototipe monetisasi

- ZIP Windows membawa executable, runtime CPU, dan bobot model. Pengguna mengekstrak seluruh ZIP dan menjalankan executable.
- Branch monetisasi menampilkan prompt kunci sebelum memuat model dan membuka kamera. Kunci salah atau pembatalan menghentikan aplikasi.
- Kunci tetap lokal hanya mendemonstrasikan alur aktivasi untuk mata kuliah. Kunci bersama di kode publik dapat diketahui dan tidak membuktikan pembelian.
- Rancangan produksi memakai transaksi terverifikasi dan lisensi unik yang ditandatangani server. Aplikasi bisa memverifikasi tanda tangan secara offline dengan public key.
- Build portable belum memakai tanda tangan penerbit tepercaya. Smart App Control dapat memblokirnya di perangkat tertentu.
