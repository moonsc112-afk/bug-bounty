# Reward balance reconciliation

Gunakan ini saat kurva lelang sudah cocok tetapi `totalRealisedLiquidity` tidak sama dengan saldo senior dan treasury saja. Tujuannya mengatribusikan sisa saldo ke actor yang berhak, bukan menyebut anomali lebih awal.

## Siapa yang bisa punya saldo realised

Pada pool bertipe Arcadia, `realisedLiquidityOf` dikreditkan ke:

- tranche saat deposit dan donasi, serta bagian bunga dan fee;
- treasury saat bunga, fee likuidasi, dan sisa pembulatan;
- owner akun saat likuidasi menyisakan surplus;
- initiator saat likuidasi dimulai;
- terminator saat lelang ditutup.

Jadi persamaan yang benar adalah `totalRealisedLiquidity = sum(semua saldo realised di atas)`, bukan hanya `senior + treasury`.

## Mengambil seluruh log historis

Blockscout v1 `getLogs` membatasi jumlah hasil dan mudah kena 429. Untuk riwayat penuh, pakai endpoint v2:

```
GET /api/v2/addresses/<pool>/logs?topic=<topic0>
```

Lanjutkan dengan `next_page_params` sampai tidak ada halaman berikutnya. Perhatikan:

- parameter filter bernama `topic`, bukan `topic0`;
- `from_block` tidak diterima di endpoint ini;
- `next_page_params` sudah berisi `topic`, `block_number`, dan `index`, jadi gunakan apa adanya untuk halaman berikutnya;
- jika terpaksa memakai v1, pecah rentang blok secara rekursif setiap kali hasil mencapai batas, dan jangan mengira `Too many requests` berarti tidak ada log.

## Enumerasi actor

1. **Owner akun.** Ambil seluruh akun dari `allAccounts(uint256)` sampai `allAccountsLength()`. Untuk tiap akun panggil `ownerOfAccount(address)` pada blok acuan, kumpulkan alamat unik, lalu baca `liquidityOf` atau mapping realised. Dedupe sebelum menjumlahkan.
2. **Owner historis.** Jika surplus mungkin dikreditkan sebelum akun berpindah tangan, baca `accountIndex(account)` di Factory, lalu `ownerOf(tokenId)` pada blok awal lelang lewat `eth_call` arsip. Di Factory bertipe ERC721, tokenId adalah `accountIndex` satu-based. Bandingkan dengan owner saat ini; hanya alamat tambahan yang perlu diuji.
3. **Initiator.** Ambil `from` dan `to` dari transaksi yang memancarkan `AuctionStarted`. Jika panggilan lewat router, immediate caller bisa berbeda dari `from`, jadi uji keduanya.
4. **Terminator.** `AuctionFinished` tidak menuliskan alamat terminator. Ambil receipt transaksi yang memancarkan `AuctionFinished`, lalu cari transfer aset dari akun yang sedang dilelang ke penerima mana pun. Penerima aset pada transaksi penutup itulah bidder/terminator; baca saldonya. Ini menangkap reward yang masih tersimpan di kontrak bidder dan belum ditarik.
5. **Snapshot aset.** Untuk tiap lelang, bandingkan `getAuctionInformationArrays(account)` dengan `generateAssetData()` akun pada blok `startBlock + 1`. Keduanya harus sama persis untuk alamat, id, dan jumlah. Ini menguji bahwa snapshot lelang benar-benar berasal dari aset akun.

## Rekonsiliasi

Susun tabel: TRL dikurangi realised senior dan treasury, lalu dikurangi jumlah owner, initiator, dan terminator yang ditemukan. Laporkan sisa sebagai belum teratribusi, bukan temuan. Jika sisa kecil dan semua actor sudah dienumerasi, jangan memaksa klaim bug; sebutkan batasnya.

- Hitung total `terminationReward` dari seluruh `AuctionFinished` sebagai batas atas reward yang mungkin belum ditarik. Kalau sisa jauh di bawah total itu dan semua bidder sudah diuji, hentikan pengejaran; sisa kecil tanpa `debug_storageRangeAt` bukan alasan menunda handoff.
- Uji tiga kandidat terminator: `from` transaksi, `to` transaksi, dan penerima aset di receipt. Panggilan lewat router membuat `from` bukan terminator sebenarnya; hanya penerima aset yang menangkap reward di kontrak bidder.
- Normalisasi nama field sebelum join: Blockscout v2 memakai `transaction_hash`, v1 memakai `transactionHash`. Jangan campur keduanya dalam satu join.
- Batch receipt publik bisa mengembalikan sebagian hasil lalu nol. Hitung receipt yang gagal, ulangi dengan panggilan tunggal dan rotasi endpoint, dan jangan menyimpulkan bidder hilang dari batch pendek.

## Jebakan

- Alamat dari topik log berupa 40 hex tanpa `0x`; tambahkan prefix sebelum membandingkan dengan `from` atau `to`.
- Selalu turunkan huruf kedua sisi sebelum membandingkan alamat checksum.
- Response batch JSON-RPC yang kosong atau lebih pendek dari permintaan menandakan throttling, bukan tidak ada transaksi. Gunakan batch lebih kecil atau panggilan tunggal dengan rotasi endpoint, dan catat jumlah receipt gagal.
- Jika satu akun memiliki beberapa lelang, pasangkan start dan finish berdasarkan blok, bukan berdasarkan dictionary yang menimpa entri lama.
- Jangan menjumlahkan alamat yang sama dua kali ketika actor memiliki beberapa peran.
- Bukti harus menyertakan blok pembacaan; saldo live berubah saat actor menarik reward.
