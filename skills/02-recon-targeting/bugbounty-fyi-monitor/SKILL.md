---
name: bugbounty-fyi-monitor
description: "Use when monitoring/scraping bugbounty.fyi bounties."
version: 1.0.1
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [bugbounty, monitoring, rss, scraping, cron]
---

# bugbounty.fyi monitor + scraping

## When to Use
- User menyebut monitor bug bounty / perubahan scope/reward dari bugbounty.fyi.
- Perlu scraping atau filter daftar program/queue dari bugbounty.fyi lagi.
- Perlu menyesuaikan cron "bugbounty.fyi watch" (tambah/hapus program, pause).

## Setup aktif di mesin ini (user's Windows box)
- Script monitor: `~/AppData/Local/hermes/scripts/bugbounty_monitor.py` (versi lama: `bugbounty_monitor_v1.bak`)
  - Watchlist: `watchlist.json` di folder `scripts/` — 1.020 program berbayar: 8 platform web3 (Immunefi, Cantina, Sherlock, HackenProof, Remedy, BugRap, CertiK, AuditOne), Sorona (475 OSS), 11 self-hosted terkurasi (Frax, Tether, Cygnus, Beanstalk, Nomad, Eclipse, Dapper, Across, Squads, Glow, Bullpen). Entry: slug -> {name, platform, reward, priority?}; 48 program incaran ditandai `priority: true`.
  - State: `bugbounty_monitor_state.json` (guids yang sudah dilihat + `last_scan_day`; jangan diedit manual).
- Dua fungsi: (1) tiap run — diff RSS /changes.rss vs watchlist, dengan blok 💰 terpisah untuk reward naik pada 48 incaran prioritas dan 🔴 terpisah untuk program closed/paused (⭐ = incaran utama); (2) sekali sehari — scan program baru via halaman `launched=30` per platform (termasuk Sorona dengan `&oss=1`), tambah otomatis ke watchlist. Alert program baru hanya jika **scope kontrak terverifikasi** DAN reward >= $50.000; fungsi `program_page_scope(slug)` mem-parsing seksi scope halaman program.
- Semua fetch (RSS + SSR) pakai 3x retry dengan backoff 2s/4s dan timeout 35s+ — situs sering timeout/502; jangan hapus retry ini. Backup versi lama: `bugbounty_monitor_v1.bak`, `bugbounty_monitor_v2.bak`, `bugbounty_monitor_v3.bak`.
- Fallback transport (v3): kalau urllib gagal ATAU yang balik halaman challenge/body < 800 byte, `fetch()` pindah ke `scrapling_fetch()` lewat WSL (`/root/scrapling-venv/bin/python`, `Fetcher.get(url).body` ditulis ke file, decode utf-8). Ini HTTP impersonate TLS, bukan browser, jadi tidak butuh Chromium dan selesai dalam hitungan detik. `scan_new_programs()` memanggil `fetch(url, force_scrapling=True)` kalau `parse_ssr_rows` menghasilkan 0 baris dari halaman 200.
- Jangan pakai `scrapling extract get` untuk RSS: output CLI dinormalisasi (dibungkus `<body>`), jadi XML-nya rusak. `Fetcher.get(...).body` memberi 43 KB byte-identik mulai `<?xml` dengan 100 item. Uji fallback tanpa menyentuh state asli: monkeypatch `m.urllib.request.urlopen` jadi raise, lalu `m.fetch(m.FEED_URL, attempts=1)` harus tetap mengembalikan 100 item.
- Cron: job "bugbounty.fyi watch (semua platform web3)" — every 30m, `no_agent=true`, deliver origin. Kelola via `cronjob_manage` (list first, then pause/resume/remove/update).
- Perilaku script: stdout kosong kalau tidak ada yang baru (watchdog pattern — tidak ada spam); run pertama = baseline; `--demo`/`--list`/`--scan` untuk uji manual.
- Verifikasi jalur alert setelah mengubah script/feed: import `bugbounty_monitor` sebagai modul di python, set `m.STATE_PATH` ke file temp (JANGAN sentuh state asli), jalankan `m.main()` (baseline), hapus 1 guid dari state temp, jalankan lagi → harus keluar digest "1 kejadian baru", lalu run ketiga harus silent. Catatan: python native dan bash melihat `/tmp` berbeda (C:\tmp vs MSYS tmp) — selalu pakai path Windows eksplisit untuk file temp lintas-tool.

## Kenapa 30 menit (penting)
`https://bugbounty.fyi/changes.rss` hanya memuat window ~100 kejadian terakhir. Pada jam sibuk itu < 1 jam (ukur: 100 item = 58 menit). Interval polling > 1 jam akan kehilangan event. Jangan naikkan ke harian.
Untuk jendela beberapa hari, jangan mengandalkan RSS: fetch `https://bugbounty.fyi/changes?platform=<immunefi|cantina|sherlock|hackenproof>` (server-rendered) lalu baca baris tanggal + aksi. Halaman ini menyimpan sekitar dua minggu (event 25 Nov masih ada saat dicek 5 Des), sedangkan RSS hanya ~1 jam. Filter per platform di query, bukan scrape semua lalu grep.
Kategori RSS yang pernah terlihat: `scope_added`, `scope_removed`, `program_launched` (judul "X: New public program."), `program_reactivated`, `program_paused`, `reward_raised`, `reward_cut`, `reward_tier_added`. `m.parse_rss()` mengembalikan item dengan field `ts` (contoh `05 Dec 02:03`), bukan `pubDate`; memfilter `item["pub"]` menghasilkan nol hasil. Kalau butuh jendela presisi, parse XML mentah untuk `pubDate`. Blok 🆕 di digest berasal dari scan harian `launched=30`, bukan dari RSS, meski event launch biasanya juga muncul di window RSS yang sama. Cara merekonsiliasi angka aggregator dengan feed ada di bawah.

## Verifikasi digest aggregator "last 24 hours"

Saat user menempel post aggregator yang merangkum perubahan 24 jam (program baru, back open, reward tier, scope drop), jangan percaya hitungannya. Rekonsiliasi dengan feed primer:

1. Ambil `created_at` dari mirror fxtwitter untuk post aggregator. Itu UTC dan merupakan ujung jendela 24 jam. Timestamp yang tampil di attached context atau di UI X bisa waktu pembaca (viewer-local), jadi jangan dipakai untuk menghitung jendela.
2. Fetch `https://bugbounty.fyi/changes.rss`, parse dengan `xml.etree.ElementTree`, kumpulkan `title`, `link`, `pubDate`, `category` per item. Filter event yang `pubDate`-nya berada di dalam jendela. Event dengan `pubDate` setelah `created_at` post tidak boleh diklaim sebagai isi post itu, walau feed diambil belakangan.
3. Kelompokkan menurut `category`. Jangan samakan angka aggregator dengan jumlah event feed: VDP baru sering tidak dihitung sebagai "program baru berbayar", dan jumlah `program_reactivated` di feed bisa jauh lebih banyak dari angka "back open" di post. Sebut ketidaksesuaiannya, jangan memilih salah satu secara diam-diam.
4. Untuk klaim "added reward tiers" atau "raised bounties", cek apakah program yang sama punya event `reward_cut` dalam jendela yang sama. Tier baru dan penghapusan max reward bisa masuk dalam waktu satu jam; angka lama di post lalu menyesatkan. Bedakan perubahan satu tier dari headline "up to $X": plafon tertinggi sering tidak berubah saat hanya satu tier menengah naik, jadi sebut tier yang berubah dan tier yang tetap. Event `reward_cut` yang terjadi setelah `created_at` post adalah kondisi halaman sekarang, bukan isi post; laporkan terpisah. Cek halaman `programs/<slug>` live sebelum mengutip angka reward. Kalau feed mencatat "tier added" lalu "max removed" dengan angka identik dalam beberapa jam, fetch ulang halaman platform dengan query cache-buster plus header `Cache-Control: no-cache`, lalu cross-check lewat `r.jina.ai/<URL>`; kalau keduanya masih menampilkan angka itu, sebut pasangan event sebagai artefak pencatatan aggregator atas edit tabel, bukan pemotongan bounty, dan pakai angka halaman platform sebagai kondisi sekarang. Untuk memutus apakah tier benar-benar baru, bandingkan dengan arsip halaman platform (resep: `opportunity-vetting/references/immunefi-program-page.md`).
5. Untuk klaim "scope drop", cari event `scope_removed` dengan aset terbanyak di jendela. Beberapa listing bisa mencatat penghapusan repo yang sama pada jam berbeda, dan event setelah jam post bukan bagian dari ringkasan.
6. Baca baris "At a glance" di halaman program untuk platform tujuannya. Frasa `Report on Cantina` menandakan audit contest dengan pool hadiah, bukan bounty per bug. Sampaikan sebagai pool, jangan sebagai "up to $X per temuan".
7. Freshness listing bukan liveness. `Last change`, event `scope_added`, dan daftar target baru di bugbounty.fyi bisa muncul pada engagement yang sedang di-pause platformnya. Buka halaman platform tujuannya dulu: banner status dan tanggal pause di Bugcrowd, feed Activity berisi suspend/unsuspend di Intigriti. Program yang paused tetap di-skip walaupun aggregator menampilkan scope baru. Istilah "N new targets" juga perlu cek policy platform: aset web yang baru muncul di tabel scope aggregator sering sudah tercantum di prosa policy beberapa minggu sebelumnya, jadi `scope_added` bisa hanya formalisasi tabel. Bandingkan tanggal policy dan riwayat perubahan; sebut re-listing kalau begitu. Kalau satu program punya beberapa baris dalam jendela yang sama, baris TERBARU yang menang: `Back` sore lalu `Paused` tengah malam berarti program sudah tutup lagi. Untuk Intigriti, `status` (3 open, 4 suspended) dan `lastActivity` di endpoint program memberi timestamp yang sama; resep field-nya di `opportunity-vetting` → `opportunity-vetting: references/bounty-program-verification.md`.

Untuk klaim `N new targets` di program HackerOne, jangan pakai event `scope_added` saja. H1 GraphQL `team(handle:).structured_scopes(archived:false){edges{node{asset_identifier asset_type created_at}}}` memberi tanggal per aset, dan event pertama sebuah listing baru bisa mencatat aset lama sebagai added lalu removed dalam satu jam (artefak snapshot, bukan perubahan platform). Handle H1 bisa berubah saat entity berganti (program X/xAI pindah dari `x` ke `spacexsi`), jadi query handle dari halaman live. Angka top bounty team-level adalah maksimum lintas grup: grup aset yang baru diakuisisi bisa punya tabel lebih rendah (Cursor Family critical max $3.000 vs $20.000 di grup X/Grok), jadi baca tabel per grup sebelum mengutip angka ke user.

Keluaran: tabel per klaim aggregator berisi angka post, angka feed, dan sumber yang dipakai, lalu rekomendasi program yang benar-benar relevan dengan stack user.

## Scraping situs
- Filter URL: `?kind=bounty`, `sort=reward|launched|recent|scope|response`, `harbor=1`, `nokyc=1`, `oss=1`, `asset=...`, `on[0]=<platform>`, `q=<teks>`, `fresh=30`, `launched=30`.
- **Pagination client-side**: tombol `Next »` (50 baris/halaman). Klik via JS, tunggu baris pertama berubah sebelum baca; jangan andalkan `?page=N` (return kosong).
- **RSS memotong event jadi "... dan N lainnya".** Untuk daftar lengkap alamat yang masuk atau keluar scope, buka `https://bugbounty.fyi/changes?q=<nama program>`: tiap alamat muncul sebagai baris `Scope +` / `Scope −` sendiri pada timestamp yang sama, dan halaman ini ter-render server-side jadi `urllib` cukup. Event `scope_added` hampir selalu berpasangan dengan `scope_removed` di detik yang sama, pola tukar alamat implementasi di balik proxy, jadi laporkan perubahan net dan cek `eth_getCode` pada alamat yang keluar untuk membuktikan kontraknya masih ter-deploy dan hanya lepas dari scope. Angka "N target baru" diverifikasi ke field `addedAt` di halaman platform, bukan ke jumlah baris di sini. Resep halaman Immunefi: `opportunity-vetting/references/immunefi-program-page.md`.
- **Tanpa API JSON** (performance entries cuma Cloudflare/GA), Livewire app — tapi halaman pertama ter-render server-side → urllib biasa bisa scrape. Baris di `<tr wire:key=...>`; regex per chunk: slug dari `href="https://bugbounty.fyi/programs/<slug>"`, platform dari `lg:table-cell`, scope dari `sm:table-cell text-fg-2`, reward dari `num font-semibold`, floor dari `num block text-xs text-muted`. Buang komentar `<!--[...]-->` dulu.
- **Deteksi program baru tanpa browser**: filter `launched=30&sort=launched`, halaman 1 = 50 terbaru; per platform web3 biasanya < 10 program/30 hari → 1 halaman cukup.
- Struktur baris tabel: cells = `[icon, nama, domain, flags...]`, lalu `[platform, scope, response, "reward | from $floor"]`.
- Halaman program: **server-rendered juga** → `urllib` cukup untuk `https://bugbounty.fyi/programs/<slug>` (hanya halaman daftar yang butuh browser); ambil teksnya lalu regex `Top reward`, `Top severity paid`, `Assets in scope`, `Last change`, `At a glance`, dan seksi `Scope`.
  Field `Top severity paid` adalah label severitas tertinggi dengan reward terdaftar, bukan bukti ada payout. Klaim payout dari berita, misalnya fase privat, tetap klaim terpisah dan jangan disamakan dengan riwayat pembayaran platform.
  Baca juga `Fee per report` (biaya tetap per laporan) dan `Earlier reward tables (1)` yang memuat nilai tier lama beserta rentang tanggalnya saat memverifikasi klaim kenaikan. Kalau seksi itu tidak ada di halaman, jangan simpulkan tidak ada riwayat reward; ambil snapshot lama halaman platform lewat Wayback CDX API. Hitungan aset bisa bertentangan dalam satu halaman, misalnya header `Assets in scope 218` versus seksi `Total Assets in Scope 222` dengan rincian `Smart contracts 216`. Kutip keduanya dengan label sumber, jangan dirata-rata.
- **Slug program bisa menyimpan dua program berbeda untuk satu proyek.** `beanstalk-sherlock` di bugbounty.fyi adalah program Sherlock baru dengan top $50.000 dan 22 aset, sedangkan program Immunefi Beanstalk punya maximum $1,1 juta. Jangan pernah menggabungkan angkanya. Cek field `Report on` di halaman program untuk tahu platform mana yang jadi sumber reward, lalu verifikasi ke halaman platform itu.
- **Tab scope Sherlock tidak ikut ter-render di teks biasa.** `web_extract` pada `?tab=scope` hanya mengembalikan judul "Contracts in scope" tanpa baris. Fetch HTML mentah dengan `urllib` dan regex pola Next.js `\\"network\\":\\"([A-Z]+)\\",\\"address\\":\\"(0x...)\\",\\"displayName\\":\\"(...)\\"` untuk mendapatkan pasangan chain, alamat, dan nama kontrak. Verifikasi bytecode dengan `eth_getCode` di RPC chain yang bersangkutan: alamat yang sama bisa kosong di Ethereum tetapi hidup di Arbitrum.
- **Alamat kontrak di scope bisa berupa implementation di balik proxy.** Cek slot EIP-1967 (`0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc`) dan panggil state (`owner`, `getTreasury`, `getToken`) di alamat proxy, bukan implementation. Implementation yang di-deploy langsung lalu memanggil `_disableInitializers()` akan selalu revert pada `initialize()` dan bisa tampak mati padahal proxy-nya live. TVL pool staking bisa berada di surrogate per-user, bukan di saldo pool; baca event `Deposited`/`SurrogateDeployed` dan saldo surrogate sebelum menyimpulkan zero TVL.
- **Ambil daftar alamat in-scope langsung dari HTML mentah** kalau tabel scope di-render client-side dan teksnya cuma `...`: regex `0x[a-fA-F0-9]{40}` dari halaman `programs/<slug>` yang di-fetch dengan `m.fetch`, lalu dedupe huruf besar/kecil. Tiap alamat biasanya berdekatan dengan tautan explorer, jadi ini cukup untuk dapat 15/15 alamat tanpa browser. Cross-check dengan Sourcify (chainId benar) sebelum memakai salah satunya untuk klaim.
- **Filter scope kontrak via HTTP (tanpa browser)**: cari frase `assets you may test`, buang `<script>`/tag, baca pasangan label + angka (`Smart contracts`, `Source code`, `Web`, dll). Lolos kalau ada `Smart contracts`, atau `Source code` + keyword `contract|solidity|anchor|evm|solana|rust`. Jangan grep seluruh halaman: kata `Programs` muncul di navigasi semua halaman (false positive). Uji real: Kamino/Metric/Exactly/1inch lolos; Booking/Glow/Bullpen/Chainlink-node tidak.
- **Survei terstruktur tanpa parse ulang**: import script monitor sebagai modul
  (`importlib.util.spec_from_file_location` dari path script-nya) lalu panggil
  `m.parse_ssr_rows(m.fetch(m.SCAN_URL.format(plat[0], ""), timeout=60))` untuk tiap entry `m.PLATFORMS`.
  `m.PLATFORMS` berisi tuple `(slug, label, suffix)` dan `m.SCAN_URL` punya dua placeholder,
  jadi `.format(slug)` saja menghasilkan URL yang salah.
  Hasilnya baris dict `{slug, name, platform, scope, reward, floor}` siap diurutkan/di-filter
  dengan Python — jauh lebih cepat dan tahan perubahan markup daripada menulis regex SSR sendiri.
  Ini cara menjalankan survei "apa yang launch 30 hari terakhir di semua platform" sekali jalan.
- **Bangun pool kandidat dari halaman per platform.** `parse_ssr_rows` menerima URL apa pun, bukan
  hanya `m.SCAN_URL`: `https://bugbounty.fyi/programs?kind=bounty&on%5B0%5D=<platform>&sort=reward`
  mengembalikan 50 baris teratas platform itu. Dedupe dengan dict ber-key `slug`, lalu filter reward
  di Python (mis. `100_000 <= v <= 1_500_000`). Delapan platform menghasilkan ~300 program unik,
  cukup untuk shortlist tanpa membuka browser atau pagination.
- **Slug platform tujuan sering berbeda dari slug bugbounty.fyi.** Jangan menebak URL platform dari
  slug bb.fyi: pola seperti `<project>-for-eth` bisa menjadi `staderforeth` dan `meth-protocol`
  menjadi `mETH`. Fetch halaman `programs/<slug>` lalu regex tautan platform aslinya
  (`https://immunefi.com/bug-bounty/<slug>/...`); tebakan menghasilkan 404 dan membuang satu fetch
  per program. Setelah dapat URL-nya, baru baca tabel reward, KYC, dan known issues di sana.
- **`Last change` di halaman program adalah perubahan scope, bukan tanggal audit.** Untuk kriteria
  "audit terakhir lama", baca `Last Updated` di halaman platform dan daftar audit di docs proyek
  (PDF audit biasanya memuat periode engagement di halaman pertama). Jangan menyimpulkan umur audit
  dari `Last change`, dan jangan menyamakan umur listing dengan umur kode.
- **Cross-check prior work sebelum shortlist, bukan setelahnya.** Untuk tiap kandidat hasil scan:
  (1) grep seluruh register `bounty-target-verdicts` untuk nama dan aliasnya, bukan hanya heading;
  (2) `ls E:/audit/<slug>/` dan baca `engagement-status.md` atau `VERDICT-*.md` bila ada;
  (3) tulis status sebenarnya (parked / GO terbatas / recon) ke dalam shortlist itu sendiri, lalu buang
  permukaan yang sudah negatif. Listing baru di bugbounty.fyi bisa saja sudah punya engagement
  lengkap yang diparkir pada sesi sebelumnya; mengusulkannya kembali membuang pilihan user dan
  membuat scan tidak dipercaya. Lakukan ini SEBELUM mengusulkan target, bukan setelah diingatkan.
- **Inventaris delta otomatis:** `scripts/delta_scan.py` mengubah watchlist menjadi JSONL berisi repo,
  alamat in-scope, slot implementasi EIP-1967, tanggal verifikasi implementasi, dan tautan audit.
  Jalankan sebagai pass pertama sebelum gate manual; `verified_at` bukan tanggal deploy dan sampel
  default 6 alamat serta 4 repo bisa melewatkan implementasi yang lebih baru.
- Badge `New` / filter `launched=30` = umur **LISTING**, bukan umur kode — verifikasi umur kode dulu (lihat skill `new-feature-bug-hunt`) sebelum menghabiskan waktu pada target yang sudah diaudit.
- Situs sering 502 (bad gateway) dan navigate timeout flaky: retry 1-2x setelah 3-5 detik; treat "Bad gateway" sebagai kegagalan.
- KYC terdeteksi dari frasa "KYC to get paid" / "Proof of identity needed" (kalau tidak muncul = tidak disebut, bukan berarti bebas KYC).

## Konteks user
- Fokus: EVM + Solana smart contract, hanya impact loss-of-funds yang dibayar, workflow PoC + KYC ditangani sendiri.
- Deliverable tersimpan juga di Desktop user: `bugbounty-legit-list.md`, `bugbounty-shortlist-evm-solana.md/.csv`, `bugbounty-queue-....csv`, `bugbounty-target-kamino-recon.md`.
- Saat menilai legitimasi program: bedakan **deposit refundable** (Sherlock: USDC 250 per report; kembali untuk valid, duplikat/known, dan invalid biasa, hangus hanya untuk spam/AI/pelanggaran aturan; kalau triager eksternal, deposit jadi bayaran triager tapi kamu dapat kredit submit) dari **fee tetap** (Immunefi mencatat fee per report di halaman program, bisa USDC 25 atau 50, tidak kembali). Fee = red flag; deposit refundable = anti-spam biasa.
- Untuk program self-hosted, verifikasi legitimasi di luar aggregator: badan hukum (register perusahaan/LEI), pendanaan, track record payout on-chain (forum/explorer), dan status program. `Top severity paid` bukan bukti payout.
