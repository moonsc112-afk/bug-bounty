# Harness skeleton for a Go reward-indexer audit

Copy into the package that owns the code. Adjust package name, imports and the
query substrings. Both doubles follow the repo's own pattern: swap the global,
restore in `t.Cleanup`.

```go
package rollback // use the REAL package name, not the directory name

import (
	"context"
	"database/sql"
	"database/sql/driver"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"sort"
	"strings"
	"testing"
	"time"

	pgdb "stake_indexer/internal/component/pg"
	rdb "stake_indexer/internal/component/redis"
	redis "github.com/go-redis/redis/v8"
)

// ---------- SQL ----------

type fixtureDriver struct {
	rowsByHeight map[uint32]map[string][]byte // adjust to the scenario
	queries      []string
}

func (d *fixtureDriver) Open(string) (driver.Conn, error) { return &fixtureConn{f: d}, nil }
func (d *fixtureDriver) Connect(context.Context) (driver.Conn, error) {
	return &fixtureConn{f: d}, nil
}
func (d *fixtureDriver) Driver() driver.Driver { return d }

type fixtureConn struct {
	driver.Conn
	f *fixtureDriver
}

func (*fixtureConn) Prepare(string) (driver.Stmt, error) { return nil, errors.New("unused") }
func (*fixtureConn) Close() error                        { return nil }
func (*fixtureConn) Begin() (driver.Tx, error)           { return nil, errors.New("unused") }

func (c *fixtureConn) BeginTx(context.Context, driver.TxOptions) (driver.Tx, error) {
	return &fixtureTx{f: c.f}, nil
}

type fixtureTx struct {
	driver.Tx
	f *fixtureDriver
}

func (*fixtureTx) Commit() error   { return nil }
func (*fixtureTx) Rollback() error { return nil }
func (t *fixtureTx) ExecContext(_ context.Context, q string, _ []driver.NamedValue) (driver.Result, error) {
	t.f.queries = append(t.f.queries, q)
	return driver.RowsAffected(1), nil
}

func (c *fixtureConn) QueryContext(_ context.Context, q string, args []driver.NamedValue) (driver.Rows, error) {
	c.f.queries = append(c.f.queries, q)
	height := uint32(0)
	if len(args) > 0 {
		if v, ok := args[0].Value.(int64); ok {
			height = uint32(v)
		}
	}
	if !strings.Contains(q, "indexer_undo_new") {
		return nil, fmt.Errorf("unexpected query: %s", q)
	}
	src := c.f.rowsByHeight[height]
	keys := make([]string, 0, len(src))
	for k := range src {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	vals := make([][]driver.Value, 0, len(keys))
	for _, k := range keys {
		// the production reader hex-decodes the stored outpoint
		vals = append(vals, []driver.Value{hex.EncodeToString([]byte(k)), src[k]})
	}
	return &fixtureRows{cols: []string{"outpoint", "utxo_raw"}, vals: vals}, nil
}

type fixtureRows struct {
	cols []string
	vals [][]driver.Value
}

func (r *fixtureRows) Columns() []string { return r.cols }
func (*fixtureRows) Close() error        { return nil }
func (r *fixtureRows) Next(dest []driver.Value) error {
	if len(r.vals) == 0 {
		return io.EOF
	}
	copy(dest, r.vals[0])
	r.vals = r.vals[1:]
	return nil
}

// ---------- Redis ----------

type fakeRedis struct {
	redis.UniversalClient
	utxos map[string][]byte
}

func (c *fakeRedis) Pipeline() redis.Pipeliner { return &fakePipe{c: c} }

type fakePipe struct {
	redis.Pipeliner
	c   *fakeRedis
	ops []func()
}

func (p *fakePipe) Del(_ context.Context, keys ...string) *redis.IntCmd {
	for _, k := range keys {
		k := k
		p.ops = append(p.ops, func() { delete(p.c.utxos, k) })
	}
	return redis.NewIntResult(int64(len(keys)), nil)
}

func (p *fakePipe) Set(_ context.Context, k string, v interface{}, _ time.Duration) *redis.StatusCmd {
	raw, _ := v.([]byte)
	cp := append([]byte(nil), raw...)
	p.ops = append(p.ops, func() { p.c.utxos[k] = cp })
	return redis.NewStatusResult("OK", nil)
}

func (p *fakePipe) Exec(context.Context) ([]redis.Cmder, error) {
	for _, op := range p.ops {
		op()
	}
	return nil, nil
}

func (*fakePipe) Close() error { return nil }

// ---------- wiring ----------

func runUndo(t *testing.T, f *fixtureDriver, order []uint32, seed []string) map[string]bool {
	t.Helper()
	oldDB, oldUtxo := pgdb.StakeDB, rdb.RdbUtxoClient
	t.Cleanup(func() { pgdb.StakeDB, rdb.RdbUtxoClient = oldDB, oldUtxo })

	pgdb.StakeDB = sql.OpenDB(f)
	t.Cleanup(func() { pgdb.StakeDB.Close() })

	client := &fakeRedis{utxos: map[string][]byte{}}
	for _, o := range seed {
		client.utxos[o] = []byte("raw")
	}
	rdb.RdbUtxoClient = client

	for _, h := range order {
		if err := rollbackUtxoOneBlock(h); err != nil { // real function under test
			t.Fatalf("undo %d: %v", h, err)
		}
	}
	out := map[string]bool{}
	for k := range client.utxos {
		out[k] = true
	}
	return out
}
```

## Test shape

```go
func TestUndoOrderDecidesPhantomUtxo(t *testing.T) {
	seed := []string{"w-unspent"}
	good := runUndo(t, newFixture(), []uint32{101, 100}, seed) // descending
	if !only(good, "v-preexisting") {
		t.Fatalf("descending left %v", good)
	}
	bad := runUndo(t, newFixture(), []uint32{100, 101}, seed) // negative control
	if !bad["u-created-100-spent-101"] {
		t.Fatal("control did not reproduce the phantom")
	}
}
```

Note: `constant.GetUtxoKey(outpoint)` usually prefixes the outpoint, so compare
full keys consistently. A double prefix produces a misleading "extra entry"
failure that looks like a bug in the code under test.
