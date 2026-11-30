# PHP deserialization lab (phpggc + Monolog)

Local-only harness for `deserialization-hunt`. It proves that `unserialize()` of
user data reaches a library gadget chain and executes a command.

## What it does

1. installs Monolog 3.1.0 from `composer.json` when `vendor/` is missing
2. generates a `Monolog/RCE8` payload with phpggc
3. runs `Vuln.php`, which calls `unserialize()` on the payload
4. checks the `id` output and a marker file

Copy this folder to a lab directory before running. Composer writes `vendor/`
and the scripts write payloads next to the sources.

## Requirements

- php-cli 8.x, php-mbstring, php-xml
- composer
- phpggc clone

## Setup

```bash
apt-get install -y php-cli php-mbstring php-xml composer
git clone https://github.com/ambionics/phpggc
cd php-harness
PHPGGC=/path/to/phpggc/phpggc bash run.sh
```

## Expected output

Tested with PHP 8.3.6, Composer 2.7.1, phpggc Monolog/RCE8, Monolog 3.1.0:

```text
[*] installing Monolog 3.1.0
[*] generating Monolog/RCE8 payload
    410 bytes, prefix O:28:"Mono
[*] deserializing (id output expected)
[harness] unserialize returned Monolog\Handler\GroupHandler
uid=0(root) gid=0(root) groups=0(root)
[ok] command executed
[*] generating marker payload
[ok] marker created
```

## Why Monolog 3.1.0

`Monolog/RCE8` covers 3.0.0 to 3.1.0+. Pinning the version keeps the chain
valid. The chain triggers on `__destruct` after `unserialize()` returns, so the
command output can appear after the harness line.

phpggc prints a PHP 8.3 deprecation warning (`Creation of dynamic property
Monolog\LogRecord::$mixed`) while generating. It is harmless; the harness
suppresses stderr.

## Safety

- Local files only. The payload is written to `payload.bin` and read by
  `Vuln.php`; nothing is sent over the network.
- The test commands are `id` and `touch marker.txt`.
- Do not point generated payloads at hosts outside an authorized scope.
- `Vuln.php` is a lab consumer, not a service.

## Files

- `Vuln.php`: the `unserialize()` sink.
- `composer.json`: pinned Monolog version.
- `run.sh`: install, generate, consume, verify.
