# kosakata 語彙

CLI interaktif ala *terminal agent* untuk latihan kosakata **Jepang ⇄ Indonesia**.
Python 3.13 + [uv](https://docs.astral.sh/uv/), UI dengan `rich` dan `prompt_toolkit`.

## Setup (PowerShell / Windows)

```powershell
# 1. install uv (sekali saja) kalau belum ada
winget install --id=astral-sh.uv -e

# 2. masuk ke folder project, lalu install dependensi (uv otomatis menyiapkan Python 3.13)
cd kosakata
uv sync

# 3. jalankan, arahkan ke folder data kosakata kamu (diingat untuk sesi berikutnya)
uv run kosakata --data "C:\Users\abya\OneDrive\Documents\Jepang\Kosakata"
```

Opsional — pasang sebagai perintah global supaya bisa dijalankan dari folder mana pun:

```powershell
uv tool install --editable .
kosakata
```

Tanpa `--data`, kosakata mencari (berurutan): env `KOSAKATA_DATA` → folder yang pernah diatur → `./data`.
Folder `data/` bawaan hanya berisi contoh kecil (Pelajaran 1–3).

## Format data

Satu folder berisi dua file markdown (nama file harus mengandung `Japanese` dan `Indonesian`):

```
Kosakata - Japanese.md
Kosakata - Indonesian.md
```

Isi: heading `# Pelajaran N`, lalu **satu kata per baris**. Baris ke-*n* di file Jepang dipasangkan dengan baris
ke-*n* di file Indonesia pada pelajaran yang sama. Baris yang diawali `>` dan `----` diabaikan.

- Kurung `（...）` = bentuk sopan; keduanya diterima sebagai jawaban
  (`だれ` atau `どなた`, `あの ひと` atau `あの かた`).
- `～` = placeholder; boleh dihilangkan saat menjawab.
- Beberapa arti dipisah koma (`guru, dosen`) — salah satunya sudah dianggap benar.
- Prompt yang sama (mis. `itu` muncul 4×) digabung jadi satu soal dan semua jawabannya diterima.

> Jumlah baris Jepang dan Indonesia **harus sama** per pelajaran. Kalau tidak, pelajaran itu dilewati dan
> diberi peringatan (karena pasangannya akan bergeser). Pakai `/check` untuk melihat baris yang bergeser
> secara berdampingan, atau `/set strict off` untuk memasangkan sebisanya.

## Perintah

Ketik `/` untuk melihat daftar + keterangan (Tab untuk melengkapi). Perintah juga boleh tanpa `/`.

| Perintah | Fungsi |
|---|---|
| `/quiz [pelajaran] [-d arah] [-l pelajaran] [-m mode] [-n jumlah] [--weak]` | mulai quiz (override sekali pakai) |
| `/retry` | ulangi kata yang salah dari quiz terakhir |
| `/switch` | balik arah Indonesia→Jepang ⇄ Jepang→Indonesia |
| `/direction id-ja\|ja-id\|mixed` | atur arah (mixed = campur acak) |
| `/lessons [all\|1\|1,3\|2-4]` | lihat daftar / pilih pelajaran (default `all`) |
| `/mode type\|choice\|flash` | ketik · pilihan ganda · flashcard |
| `/count N\|all` | jumlah soal per quiz |
| `/set <kunci> <nilai>` · `/settings` | pengaturan lain: `shuffle`, `typo`, `hints`, `strict`, `choices` |
| `/words [pelajaran]` · `/search <kata>` | telusuri daftar kata (Indonesia/Jepang/romaji) |
| `/check` · `/reload` · `/data [folder]` | periksa, muat ulang, atau ganti data |
| `/stats` · `/weak` · `/history` · `/reset-stats` | statistik & riwayat |
| `/help [perintah]` · `/clear` · `/exit` | sistem |

Sekali jalan tanpa masuk REPL: `kosakata quiz -d ja-id -l 1-2 -n 10`.

### Fitur quiz

- **Dua arah + campur**, pilih **semua / sebagian pelajaran** (`1`, `1,3`, `2-4`, `1-3,5`).
- **3 mode**: ketik, pilihan ganda (pengecoh dari pelajaran yang sama), flashcard (nilai diri sendiri).
- **Jawab Jepang pakai romaji**: `sensei` = `せんせい`, `konpyuutaa` = `コンピューター`. Hiragana/katakana juga boleh.
- **Toleransi typo** untuk jawaban Indonesia (`hampir benar`), bisa dimatikan.
- **Hint** `?` (huruf awal), `/skip`, `/stop`; hint mengurangi skor.
- **Skor, akurasi, waktu, streak**; ringkasan akhir + tabel kata yang salah + tawaran langsung mengulanginya.
- **Mode kata lemah** (`--weak`): hanya kata yang paling sering salah menurut statistikmu.
- Statistik per kata tersimpan di `~/.kosakata/` (ubah dengan env `KOSAKATA_HOME`).

## Struktur

```
src/kosakata/
├── core/     # logika murni: model, loader, engine quiz, kana/romaji, statistik, config
├── render/   # tampilan rich: panel soal, umpan balik, ringkasan, tabel
├── shell/    # REPL, registry perintah, completer, session, ui, warna, error
│   └── commands/   # system, quiz, settings, data, stats
├── cli.py    # entry point
└── __main__.py
```

Menambah perintah baru = fungsi dengan dekorator `@registry.command(...)` di `shell/commands/`.

## Pengembangan

```powershell
uv run pytest
uv run ruff check .
uv run ruff format .
```
