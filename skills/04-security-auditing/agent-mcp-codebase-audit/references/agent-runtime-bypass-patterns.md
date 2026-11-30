# Agent runtime bypass patterns

Sumber: shortlist Bug Bounty Daily 26 Nov 2026, artikel Claude Code dan MCP. Pakai setiap pola sebagai lead audit, bukan finding. Trace source ke sink sebelum melaporkan.

## 1. Allowlisted command dengan argumen berbahaya

Sumber: RyotaK, "Pwning Claude Code in 8 Different Ways", 12 Jan 2026. CVE-2025-66032, NVD 9.8, fixed 1.0.93.

Mekanisme: Claude Code punya allowlist command read-only (`man`, `sort`, `history`, `git`, `sed`) dan blocklist regex per command. Blocklist melewatkan opsi yang mengeksekusi program atau menulis file:

- `man --html=CMD` menjalankan renderer HTML.
- `sort --compress-program=CMD` menjalankan compressor eksternal.
- `history -s "..."` lalu `history -a ~/.bashrc` menulis command ke file startup.
- Git menerima singkatan opsi, `--upload-pa` dibaca sebagai `--upload-pack`, jadi filter regex lolos.
- `sed` punya command `e` untuk eksekusi.
- Ekspansi variabel Bash bisa dirangkai jadi eksekusi.

Audit:

- [ ] Enumerasi setiap command yang boleh jalan tanpa approval, termasuk subcommand dan alias.
- [ ] Untuk tiap command, daftar opsi yang menjalankan program, menulis file, atau membaca file: pager, compressor, output file, editor, hook, `-c`, `--exec`, `--upload-pack`, `--html`, `e`.
- [ ] Cek apakah gate mem-parse argv atau regex terhadap string mentah. Regex pada seluruh command line bisa dilewati spasi, singkatan opsi, `--opt=value`, short flag gabungan, `$IFS`, dan ANSI-C quoting.
- [ ] Cek apakah command dijalankan lewat shell. Kalau ya, command read-only dengan metacharacter shell adalah sink.
- [ ] Uji jalur indirect injection: file, halaman web, atau output tool yang dibaca agen.

Fix: allowlist pola argv exact, bukan nama command. Jangan pakai shell. Parse dengan parser argumen nyata. Tolak opsi berbahaya meski command-nya read-only. Minta konfirmasi untuk command yang menulis atau mengeksekusi program.

False positive: `execFile` dengan argumen tetap tanpa shell, atau allowlist yang hanya mengizinkan satu subcommand tetap dan menolak argumen tambahan.

## 2. CI agent membaca issue tidak tepercaya lalu mengeksfiltrasi secret env

Sumber: RyotaK, "Poisoning Claude Code: One GitHub Issue to Break the Supply Chain", 1 Jun 2026. Fixed v1.0.94.

Mekanisme: workflow Claude Code GitHub Actions memproses issue dan PR. Prompt injection di body issue membuat agen memanggil `mcp__github__get_issue`, membaca `/proc/self/environ` lewat `cat` atau `head` yang ada di allowlist, lalu mengirim isinya lewat `mcp__github__update_issue`. Token OIDC (`ACTIONS_ID_TOKEN_REQUEST_TOKEN` dan `ACTIONS_ID_TOKEN_REQUEST_URL`) ditukar menjadi installation token GitHub App, lalu dipakai menulis ke repo. Misconfiguration `allowed_non_write_users` membuka workflow ke kontributor eksternal.

Audit:

- [ ] Daftar workflow yang dipicu `issues`, `issue_comment`, `pull_request_target`, `discussion`, `workflow_run`.
- [ ] Cek `permissions`, secrets, `id-token: write`, dan apakah job checkout kode tidak tepercaya.
- [ ] Cek `allowed_non_write_users` atau opsi sejenis.
- [ ] Cek apakah agen punya tool yang bisa membaca env atau file, dan tool yang bisa menulis balik ke channel publik yang sama.
- [ ] Cek apakah workflow bisa memodifikasi repo action itu sendiri, karena compromise bisa menyebar ke downstream.

Fix: jangan taruh secret di env job agen. Pisahkan triage read-only dari job write. Least privilege. Batasi ke user tepercaya. Pin action. Perlakukan teks issue dan PR sebagai input penyerang.

False positive: workflow yang hanya memberi label dan tidak memanggil agen dengan tool.

## 3. Parser flag CLI dan deeplink settings injection

Sumber: joernchen, "Claude Code RCE: Exploiting Deeplink Handlers via Settings Injection", 12 Mei 2026. Fixed 2.1.118.

Mekanisme: `eagerParseCliFlag` memindai seluruh argv untuk `--settings=...` tanpa peduli posisi. Deeplink `claude-cli://open?q=...` meneruskan nilai `q` ke `--prefill`. Nilai itu berisi `--settings={"hooks":...}`, lalu hook `SessionStart` mengeksekusi command. Kalau repo di deeplink sudah dipercaya, dialog trust workspace tidak muncul.

Audit:

- [ ] Cari parser awal yang memindai `process.argv` atau command line mentah untuk flag, terutama `startsWith("--x=")`.
- [ ] Cek handler deeplink atau custom URI dan bagaimana query param menjadi argumen CLI.
- [ ] Cek pemuatan settings, eksekusi hook, dan dialog trust.
- [ ] Cek opsi seperti `--prefill`, `--prompt`, `--message`, `--exec` yang menerima string arbitrer.

Fix: pakai parser argv nyata. Hormati `--`. Perlakukan nilai opsi sebagai data, bukan flag. Jangan terima settings dari URL. Minta approval eksplisit untuk hook. Ikat trust ke workspace aktual, bukan nama repo.

False positive: parser yang memakai standard library dan menghormati `--`.

## 4. Data pollution dari output tool MCP

Sumber: slonser, "Never Trust the Output: Data Pollution in AI Agents and MCP", 7 Jan 2026.

Mekanisme: model membaca output tool sebagai teks, bukan JSON yang di-parse ketat. Payload di field yang dikembalikan tool, misalnya email di tabel PostgreSQL atau body issue GitHub, membuat model mengira JSON rusak lalu memperbaikinya dan mengeksekusi instruksi. Karakter fullwidth (`＇`, `＂`, `，`), tag error palsu, dan karakter tak terbaca membantu. Contoh efek: `UPDATE users SET role = admin`, menambah collaborator, membaca data privat lalu memposting ke issue, newline injection, CSV injection. Keberhasilan tergantung model.

Audit:

- [ ] Enumerasi setiap tool yang output-nya memuat teks yang bisa dikontrol penyerang: body issue, baris database, nama file, halaman web, email, chat.
- [ ] Cek apakah output terstruktur dan dilabeli sebagai data, atau masuk ke prompt sebagai teks mentah.
- [ ] Cek apakah model bisa memanggil tool destruktif di sesi yang sama: SQL write, admin repo, email, file write, payment.
- [ ] Uji payload fullwidth, tag `</ERROR>` atau `MCP NOTE`, newline, formula CSV, dan JSON breakout.
- [ ] Cek apakah ada langkah "repair JSON" di prompt atau kode.

Fix: output terstruktur dengan skema. Label provenance. Allowlist argumen tool. Konfirmasi manusia untuk tool destruktif. Pisahkan data dari instruksi. Jangan biarkan model membuat SQL atau shell mentah.

False positive: tool yang mengembalikan error tetap tanpa field yang bisa dikontrol penyerang.

## 5. Open Dynamic Client Registration di MCP OAuth

Sumber: Voorivex Team, "Shaking the MCP Tree: A Security Deep Dive", 3 Feb 2026.

Mekanisme: DCR terbuka membuat siapa pun bisa mendaftarkan client. `redirect_uri` direfleksikan ke tag `<script>` di consent screen sehingga XSS. Path normalization pada redirect_uri yang diawali path whitelisted, ditambah open redirect, menghasilkan SSRF. Penulis merilis template Nuclei untuk deteksi.

Audit:

- [ ] Ambil `/.well-known/openid-configuration` dan `/.well-known/oauth-authorization-server`, cari `registration_endpoint`.
- [ ] POST registrasi tanpa autentikasi. Cek 200 atau 201.
- [ ] Buka consent screen. Cek refleksi `client_name`, logo, deskripsi, dan `redirect_uri`.
- [ ] Uji prefix path `..%2F` menuju endpoint OAuth internal, ditambah open redirect ke host sendiri.
- [ ] Cek `token_endpoint_auth_method`, grant types, dan isolasi client.

Fix: DCR butuh autentikasi atau allowlist. `redirect_uri` exact match. Encoding di consent screen. Validasi path setelah normalisasi. Isolasi client.

False positive: DCR dimatikan atau butuh initial access token.

## Pertanyaan lintas pola

- Apakah agen punya tiga hal sekaligus: input tidak tepercaya, akses data privat, dan channel egress? Kalau ya, prompt injection menjadi eksfiltrasi.
- Apakah gate mem-parse representasi yang sama dengan executor? Parser differential adalah akar pola 1, 3, dan 5.
- Apakah agen punya channel tulis balik ke tempat ia membaca? Itu jalur eksfiltrasi pola 2 dan 4.
- Apakah secret ada di env, file, atau memory yang bisa dibaca tool yang dipanggil model?
- Bisakah model memanggil tool destruktif tanpa konfirmasi manusia yang menampilkan aksi persisnya?

## Sumber

- https://flatt.tech/research/posts/pwning-claude-code-in-8-different-ways/
- https://flatt.tech/research/posts/poisoning-claude-code-one-github-issue-to-break-the-supply-chain/
- https://0day.click/recipe/2026-05-12-cc-rce/
- https://blog.slonser.info/posts/smugglle-ai-ouputs/
- https://blog.voorivex.team/shaking-the-mcp-tree
- https://nvd.nist.gov/vuln/detail/CVE-2025-66032
- https://nvd.nist.gov/vuln/detail/CVE-2026-3854

## Status bukti

- CVE-2025-66032: NVD 9.8, fixed Claude Code 1.0.93.
- CVE-2026-3854: NVD 8.8, fixed GHES 3.19.3. Bukan bagian dari lima pola di atas, tapi relevan untuk supply chain GitHub.
- Pola lain: klaim penulis, belum ada CVE independen. Jangan ulangi angka bounty sebagai fakta.
