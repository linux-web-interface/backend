# Web Debian API

Backend Flask untuk antarmuka web Debian/Linux. API ini menyediakan penjelajahan filesystem, pencarian file, pengelolaan ikon desktop, code editor, dan terminal interaktif berbasis WebSocket.

## Fitur

- Penjelajahan direktori dan pengunduhan file
- Pencarian file/direktori menggunakan SQLite FTS5
- CRUD ikon desktop dalam penyimpanan JSON
- Membaca dan menyimpan file teks UTF-8
- Terminal shell interaktif melalui PTY dan WebSocket
- Worker terpisah untuk membangun indeks filesystem
- Dukungan deployment melalui Gunicorn, gevent, dan PM2

## Teknologi

- Python 3
- Flask 3
- Flask-CORS
- Flask-Sock
- SQLite dengan FTS5/trigram
- Gunicorn dan gevent
- PM2

## Persyaratan Sistem

Untuk instalasi fullstack, gunakan VM Debian/Ubuntu/Linux Mint dengan akses root/sudo dan koneksi internet. Installer memasang atau menyiapkan Git, Node.js/npm, PM2, Python venv, Apache, dan Avahi sesuai kebutuhan.

Backend memerlukan Python 3 dan SQLite dengan dukungan FTS5/trigram. Terminal dijalankan sebagai user `root` pada `/bin/bash`, sehingga aplikasi harus berjalan pada Linux yang memperbolehkan PTY.

## Struktur Direktori

```text
web-debian-api/
├── api/
│   ├── browse_routes.py
│   ├── desktop_routes.py
│   ├── editor_routes.py
│   └── terminal_routes.py
├── services/
│   ├── filesystem_scanner.py
│   ├── search_engine.py
│   └── search_index.py
├── workers/
│   └── scanner_worker.py
├── app.py
├── ecosystem.config.js
└── requirements.txt
```

## Instalasi Fullstack di VM Linux

Untuk menggunakan aplikasi lengkap, jalankan installer dari repository `scripts` di VM Linux, bukan dari folder backend ini. Installer akan mengambil frontend dan backend, memasang dependency, membangun frontend, mengatur Apache sebagai web server/reverse proxy, menyiapkan Avahi dan firewall, lalu menjalankan backend serta scanner menggunakan PM2.

```bash
git clone https://github.com/linux-web-interface/scripts.git
cd scripts
sudo bash install.sh
```

Installer berjalan secara interaktif. Ikuti prompt untuk memilih hostname dan network interface yang akan digunakan oleh Avahi. Setelah selesai, alamat yang ditampilkan installer berbentuk:

```text
http://<hostname>.local
```

Secara default, installer menempatkan frontend di `/var/www/lwi-fe` dan backend di `/opt/lwi-be`. Jika direktori sudah ada, installer akan menanyakan apakah isinya ingin diperbarui/ditimpa. Perintah `lwi` juga dipasang untuk mengelola layanan.

> **Perhatian jaringan:** installer dapat menambahkan konfigurasi IP statis `192.168.1.1` ke `/etc/network/interfaces` jika file tersebut tersedia dan interface yang dipilih belum memiliki konfigurasi. Installer juga merestart layanan networking, mengaktifkan UFW, serta membuka port 80 dan 443. Periksa konfigurasi jaringan VM dan pastikan Anda punya akses konsol sebelum menjalankannya, terutama jika terhubung melalui SSH. Port 443 dibuka oleh installer, tetapi konfigurasi Apache yang disediakan saat ini melayani HTTP pada port 80; HTTPS belum dikonfigurasi oleh skrip tersebut.

Untuk VM dalam mode NAT, hostname `.local` mungkin tidak dapat diakses langsung dari host; atur port forwarding dan resolusi nama sesuai hypervisor. Pada mode bridged, akses melalui jaringan yang sama dan pastikan Avahi/mDNS tersedia.

Dokumentasi dan skrip instalasi: [linux-web-interface/scripts](https://github.com/linux-web-interface/scripts).

## Instalasi Backend Saja (Standalone)

Gunakan instruksi ini jika ingin menjalankan backend secara terpisah untuk pengembangan atau pengujian. Langkah ini tidak memasang frontend, Apache, Avahi, atau menyiapkan firewall.

Masuk ke direktori backend:

```bash
cd web-debian-api
```

Buat dan aktifkan virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install dependency:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Jalankan worker untuk membuat database dan indeks pencarian awal:

```bash
python -m workers.scanner_worker
```

Jika indeks sudah berstatus `completed`, worker akan melewati pemindaian berikutnya.

## Menjalankan untuk Pengembangan

```bash
python app.py
```

Server akan berjalan di:

```text
http://0.0.0.0:5000
```

Gunakan mode ini sebagai root atau user yang memiliki akses ke proses, file, dan terminal yang ingin ditampilkan.

## Menjalankan dengan Gunicorn

```bash
gunicorn -w 1 -b 0.0.0.0:5000 -k gevent app:app
```

## Menjalankan dengan PM2

`ecosystem.config.js` menjalankan dua proses:

- `lwi-backend`: server API dan WebSocket
- `lwi-scanner`: pembuat indeks filesystem

Konfigurasi tersebut saat ini menggunakan `/opt/lwi-be` sebagai direktori kerja. Sesuaikan nama aplikasi, `cwd`, dan path virtual environment bila backend ditempatkan di lokasi lain.

```bash
cd /opt/lwi-be
pm2 start ecosystem.config.js
pm2 status
pm2 logs
```

Simpan proses agar aktif kembali setelah restart:

```bash
pm2 save
pm2 startup
```

## Penyimpanan Data

Backend menyimpan data permanen di:

```text
/var/lib/linux-web-interface/
├── desktop.json
├── search.db
└── scanner.lock
```

- `desktop.json` menyimpan ikon desktop.
- `search.db` menyimpan metadata filesystem dan indeks pencarian.
- `scanner.lock` mencegah dua proses pemindai berjalan bersamaan.

Pastikan user proses memiliki akses tulis ke direktori tersebut.

## Konfigurasi CORS

Origin yang diizinkan saat ini adalah:

- `http://localhost:5173`
- Host dengan pola `http://<nama-host>.local:<port>`

Metode yang diizinkan meliputi `GET`, `POST`, `PUT`, `DELETE`, dan `OPTIONS`.

## Endpoint REST

### Penjelajahan

#### Daftar isi direktori

```http
GET /api/browse/ atau GET /api/browse/{path}
```

Contoh:

```bash
curl "http://localhost:5000/api/browse/etc"
```

Mengembalikan:

```json
{
  "current_dir": "/etc",
  "total_items": 10,
  "items": []
}
```

Setiap item berisi `name`, `type`, `path`, `size_bytes`, dan `modified_at`.

#### Mengunduh file

Gunakan endpoint yang sama dengan path file:

```bash
curl -OJ "http://localhost:5000/api/browse/etc/hostname"
```

#### Pencarian filesystem

```http
GET /api/search?q={kata_kunci}&limit={jumlah}&offset={offset}
```

Contoh:

```bash
curl "http://localhost:5000/api/search?q=nginx&limit=50&offset=0"
```

- `q` wajib diisi dan maksimal 200 karakter
- `limit` bernilai `1-500`; default `500`
- `offset` harus bernilai nol atau positif

### Desktop

#### Membaca semua ikon

```http
GET /api/desktop
```

#### Menambah ikon

```http
POST /api/desktop
Content-Type: application/json
```

```json
{
  "id": "documents",
  "name": "Documents",
  "type": "dir",
  "path": "/root/Documents",
  "pos": {
    "x": 100,
    "y": 80
  }
}
```

#### Mengubah ikon

```http
PUT /api/desktop/{item_id}
Content-Type: application/json
```

Seluruh atau sebagian field `name`, `type`, `path`, dan `pos` dapat dikirim.

#### Menghapus ikon

```http
DELETE /api/desktop/{item_id}
```

Path desktop harus absolute Linux path. Posisi `x` dan `y` harus bernilai angka tidak negatif.

### Code Editor

#### Membaca file

```http
GET /api/editor/read?path=/etc/hostname
```

#### Menyimpan file

```http
PUT /api/editor/save
Content-Type: application/json
```

```json
{
  "path": "/etc/hostname",
  "content": "debian-host\n"
}
```

Batas:

- Maksimal 2 MB
- Hanya file reguler
- Hanya teks UTF-8
- Tidak dapat mengakses `/proc`, `/sys`, `/dev`, dan `/run`
- Symbolic link tidak diperbolehkan

## WebSocket Terminal

Endpoint terminal:

```text
ws://localhost:5000/api/terminal/ws
```

Endpoint pengujian koneksi:

```text
ws://localhost:5000/api/terminal/test
```

Pesan terminal dikirim sebagai JSON.

Input keyboard:

```json
{
  "type": "input",
  "data": "ls -la\n"
}
```

Mengubah ukuran PTY:

```json
{
  "type": "resize",
  "cols": 120,
  "rows": 40
}
```

Ukuran terminal dibatasi:

- Kolom: `20-300`
- Baris: `5-120`

## Pemindaian Filesystem

Worker memindai `/` dan menyimpan metadata ke SQLite:

```bash
python -m workers.scanner_worker
```

Direktori berikut tidak dipindai:

```text
/proc
/sys
/dev
/run
/tmp
/.cache
```

Symbolic link tidak dimasukkan ke indeks. Pemindaian hanya dijalankan sekali saat status indeks belum `completed`.

## Batasan dan Keamanan

- API saat ini tidak menyediakan autentikasi bawaan.
- Terminal membuka shell `/bin/bash` sebagai `root`.
- Editor membatasi path virtual tetapi tetap dapat mengubah file reguler pada sistem.
- Jalankan API di balik reverse proxy dan batasi akses jaringan di lingkungan produksi.
- Gunakan firewall atau autentikasi tambahan untuk melindungi endpoint terminal dan editor.
- CORS hanya membatasi origin browser, bukan pengamanan API server-side.

## Troubleshooting

### Database atau direktori data tidak dapat dibuat

Pastikan proses memiliki izin root atau izin tulis:

```bash
sudo mkdir -p /var/lib/linux-web-interface
sudo chown <user>:<group> /var/lib/linux-web-interface
```

Ganti `<user>:<group>` dengan user yang menjalankan Gunicorn atau Flask.

### Gunicorn tidak dapat menggunakan gevent

Pastikan dependency terpasang:

```bash
pip install gevent
```

### Pencarian tidak menemukan hasil

Pastikan worker scanner sudah dijalankan dan statusnya `completed`:

```bash
python -m workers.scanner_worker
```-
