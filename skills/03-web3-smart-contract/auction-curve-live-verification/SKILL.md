---
name: auction-curve-live-verification
description: "Use when auditing live EVM Dutch auctions via archive RPC."
sources: operator_experience
version: 1.0.0
author: hermes-agent
license: MIT
tags: [evm, auction, audit]
related_skills: [evm-bounty-source-audit, evidence-hygiene, foundry-audit-harness]
metadata:
  hermes:
    tags: [evm, auction, audit]
    related_skills: [evm-bounty-source-audit, evidence-hygiene, foundry-audit-harness]
---

# AUCTION CURVE LIVE VERIFICATION

## When to Use

Pakai skill ini saat mengaudit lelang Dutch di EVM yang tidak punya event bid, atau ketika perlu membuktikan harga live mengikuti kurva tanpa Alchemy/QuickNode berbayar. Jangan pakai kalau kontrak tidak punya view price getter yang bisa dipanggil pada blok historis.

Verifikasi kurva harga lelang Dutch pada data mainnet tanpa trace berbayar. Pakai ini kalau kontrak liquidator tidak memancarkan event bid, tetapi `getBidPrice` tersedia sebagai view function.

## Prinsip

Bid selalu membayar `numeraire` (aset pool) ke pool lewat `auctionRepay`. Pembayaran itu meninggalkan log `Transfer` ERC20. Dari log itu kita bisa menemukan tx bid, lalu menghitung harga yang diharapkan memakai kode kontrak asli, bukan reimplementasi kurva.

## Urutan kerja

1. Ambil `AuctionStarted` dan `AuctionFinished` dari pool. Pasangkan per akun berdasarkan blok, urutkan start/finish, dan cocokkan finish pertama setelah start.
2. Untuk tiap window lelang, cari `Transfer` numeraire dengan `to = pool`. Di RPC pakai `eth_getLogs(address=numeraire, topics=[TRANSFER, null, pad32(pool)])`. Di Blockscout v1 tambahkan `topic0_2_opr=and` kalau memakai `topic0` dan `topic2` sekaligus.
3. Untuk tiap tx kandidat, baca receipt dan decode transfer aset dari akun ke bidder:
   - ERC20: `Transfer` dengan 3 topik, jumlah ada di `data`.
   - ERC721: `Transfer` dengan 4 topik, tokenId di topik keempat, jumlah 1.
   - ERC1155: `TransferSingle`, id dan jumlah di `data`.
   Susun `bidAmounts` sesuai urutan `assetAddresses`/`assetIds` snapshot.
4. Baca snapshot lelang dengan `getAuctionInformationArrays(account)` pada blok `startBlock + 1` memakai `eth_call` arsip. Struktur array: addresses, ids, amounts, shares.
5. Hitung `totalShare = sum(ceil(bidAmount_i * share_i / amount_i))`.
6. Panggil `getBidPrice(account, bidAmounts)` pada blok `bidBlock - 1` dengan state override yang menggeser `startTime` sebesar selisih timestamp dua blok. Ini membuat `block.timestamp - startTime` di call sama dengan timestamp bid asli, sehingga memakai full presisi LogExpMath kontrak.
7. Bandingkan hasil `getBidPrice` dengan jumlah transfer numeraire yang masuk ke pool di tx yang sama.

## State override startTime

`auctionInformation` mapping ada di slot M. Struct biasanya:

- slot 0: `startDebt` (128 bit), `base` (64), `cutoffTime` (32), `startTime` (32 di byte offset 24)
- slot 1: `creditor` + `minimumMargin`
- slot 2: `startPriceMultiplier`, `minPriceMultiplier`, `inAuction`

Hitung base slot = `keccak(pad32(account) . pad32(M))`. Baca slot 0 pada `bidBlock - 1`, ambil `startTime = word >> 224`, kurangi `delta = timestamp(bidBlock) - timestamp(bidBlock - 1)`, lalu tulis kembali dengan override:

```
newWord = (oldWord & ((1 << 224) - 1)) | (newStart << 224)
override = { liquidator: { stateDiff: { slotHex: wordHex } } }
```

Call: `eth_call({to: liquidator, data: getBidPriceCalldata}, bidBlock-1, override)`. Endpoint yang terbukti menerima override: publicnode dan drpc.

## Rekonsiliasi saldo realised

Setelah kurva terverifikasi, residual akuntansi umumnya bukan anomali: `realisedLiquidityOf` juga dikreditkan ke owner akun dari surplus likuidasi, ke initiator, dan ke terminator. Jangan berhenti di senior dan treasury. Lihat `references/reward-balance-reconciliation.md` untuk urutan enumerasi actor, teknik log v2, dan cara memeriksa snapshot aset.

## Jebakan yang sudah terjadi

- Topik alamat dari log biasanya 40 hex **tanpa prefix `0x`**. Kalau dibandingkan dengan `frm` bert prefix, semua bid akan terlihat nol. Tambahkan prefix sebelum compare.
- Alamat konstanta dengan checksum huruf besar tidak sama dengan `log.address.lower()`. Selalu `.lower()` di kedua sisi.
- Hasil `getBidPrice` adalah `(uint256,bool)`, artinya 64 byte. Parsing `int(result, 16)` pada seluruh string menghasilkan angka palsu sekitar `price * 2^256`. Ambil 32 byte pertama: `int(result[2:66], 16)`.
- State override memakai slot key 32 byte penuh (`0x` + 64 hex). Key pendek membuat error `odd number of digits`.
- `eth_getLogs` gratis punya batas rentang yang berubah: publicnode pernah menerima 500.000 blok, lalu membatasi 500 blok. Tenderly gateway membatasi 1000 blok tanpa key. Jangan andalkan satu rentang besar; cek error `-32602`.
- Blockscout v1 membatasi 1000 log per query dan sering kena `Too many requests`. `curl_cffi` dengan `impersonate="chrome"` sering lewat Cloudflare, tapi tetap butuh jeda dan retry. Kalau filter `topic0` dan `topic2` dipakai bersama, wajib `topic0_2_opr=and`. Jangan pernah menyimpulkan tidak ada bid dari response `Too many requests`; ulang dengan `eth_getLogs` per 900 blok lewat RPC sebelum mengklaim nol bid.
- Swap di dalam tx bid bisa menghasilkan banyak transfer USDC/WETH lain. Jumlahkan hanya transfer numeraire yang `to`-nya pool dan `from`-nya bukan akun.
- `AuctionFinished` tidak berisi harga bid. Jangan pakai itu sebagai pembanding.
- Kalau `getLogs` v1 kena 429 atau berhenti di batas hasil, pakai `/api/v2/addresses/<pool>/logs?topic=<topic0>` dan ikuti `next_page_params` sampai habis. Parameter v2 yang diterima `topic`, bukan `topic0`; `from_block` ditolak.
- Jangan menyimpulkan tidak ada data dari response batch JSON-RPC yang pendek atau kosong. Endpoint publik bisa membatasi kuota batch; verifikasi ulang dengan batch lebih kecil atau panggilan tunggal sambil merotasi endpoint.

## Cakupan klaim

- `totalShare` 10.000 sampai 10.002 wajar karena pembulatan ke atas per aset.
- Satu lelang bisa tanpa bid dan ditutup lewat `endAuction`. Itu bukan pelanggaran kurva.
- Multi-bid dalam satu lelang tidak otomatis teruji hanya karena ada banyak lelang. Cek jumlah bid per akun.
- Kalau semua bid cocok 0 wei, nyatakan invariant terpenuhi pada bid yang teramati. Jangan klaim temuan hanya karena harga sulit direkonstruksi.

## Pakai bersama

- `evm-bounty-source-audit` untuk menentukan invariant apa yang penting.
- `evidence-hygiene` untuk menyimpan tx hash, blok, dan angka yang bisa dicek ulang.
- `foundry-audit-harness` untuk uji multi-bidder di fork bila data live hanya punya satu bid per lelang.