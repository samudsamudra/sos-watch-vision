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

**Demo slide** — Ekstrak ZIP Windows, buka `SOS-Watch.exe`, lalu coba
kunci salah untuk menunjukkan startup dihentikan. Buka ulang dan masukkan
kunci demo dari README untuk melanjutkan ke kamera.

## 6. Pembelajaran dari UAV Unhan

**Pesan slide** — Pembelajaran dari UAV Unhan memberi konteks bagi tim
untuk merancang input video udara dan alur verifikasi oleh operator.

- Jalur usulan: kamera UAV → controller/receiver → HDMI OUT → capture card USB → laptop → SOS Watch.
- Pisahkan uji gambar dari uji AI. Gunakan `--preview-only` untuk memeriksa feed sebelum menjalankan YOLO.
- Bandingkan keterbacaan titik tubuh dan waktu respons pada sudut kamera berbeda, saat kamera diam, dan saat kamera bergerak.
- Status: proyek drone sudah terpisah. Kompatibilitas perangkat dan performa saat terbang belum diuji.

## 7. Roadmap night vision

**Pesan slide** — Pengembangan berikutnya menguji seberapa baik sinyal
SOS masih terbaca saat cahaya rendah.

1. Catat baseline kamera biasa pada kondisi terang, remang, dan gelap.
2. Uji input kamera low-light atau inframerah. Jika mengevaluasi kamera termal, jadikan skenario uji tersendiri karena citranya berbeda.
3. Bandingkan recall gestur, kandidat palsu per jam, dan waktu menuju L2 pada klip berlabel. Evaluasi ulang model bila titik tubuh sering hilang pada citra malam.

**Status** — Night vision masih rencana pengembangan.

## 8. Keselarasan dengan SDGs

- **[SDG 9 — Industri, Inovasi, dan Infrastruktur](https://sdgs.un.org/goals/goal9).** Tim belajar merancang prototipe visi komputer yang berjalan lokal dan bisa menerima sumber kamera berbeda. Kontribusi teknis yang dapat ditunjukkan adalah prototipe, dokumentasi, dan metode pengujian yang bisa diulang.
- **[SDG 11 — Kota dan Permukiman Berkelanjutan](https://sdgs.un.org/goals/goal11).** Sebagai arah kontribusi, SOS Watch bisa diteliti sebagai alat bantu operator menemukan sinyal visual dalam latihan respons insiden. Ukur apakah waktu operator menemukan sinyal berkurang dan berapa banyak kandidat palsu yang perlu diperiksa.

**Narasi penutup** — Kami belajar menyesuaikan teknologi dengan kondisi
lapangan dan kebutuhan operator. Kaitan SDGs menjadi arah evaluasi
prototipe. Dampak pada operasi penyelamatan belum diukur.
