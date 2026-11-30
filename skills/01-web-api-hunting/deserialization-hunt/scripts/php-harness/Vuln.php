<?php
require __DIR__ . '/vendor/autoload.php';

if ($argc < 2) {
    fwrite(STDERR, "usage: php Vuln.php <payload>\n");
    exit(2);
}

$data = file_get_contents($argv[1]);
$obj = @unserialize($data);
echo "[harness] unserialize returned "
    . (is_object($obj) ? get_class($obj) : gettype($obj))
    . "\n";
