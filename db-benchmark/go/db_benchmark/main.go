// H2Oai db-benchmark subset in Go: the Go reference for
// db-benchmark/db_benchmark.shiki.
//
//   - Q1: Low-cardinality GroupBy sum (id1: 100 groups)
//   - Q2: Low-cardinality GroupBy mean on nullable F64 column (id2: 100 groups, ~5% nulls)
//   - Q3: High-cardinality GroupBy sum / mean / count (id3: N/100 groups)
//   - Q4: GroupBy max + descending sort
//   - J1: Inner join with 100-row dimension table
//   - J2: Left join with partial-match dimension table (produces nulls)
//   - F1: Filter + group_mean pipeline
//
// A small column store built from plain slices and maps stands in for
// std.data: groups appear in first-seen order and skip missing keys and
// values, count is the number of present values, the mean of an all-missing
// group is null, sort_by is stable and puts nulls last, and joins return every
// matching right row (in right order) for each left row, followed by the
// right table's non-key columns. Joins and filters materialise every column.
// Data, sizes and timed regions mirror the Shiki program.
package main

import (
	"errors"
	"fmt"
	"math"
	"os"
	"sort"
	"strconv"
	"time"
)

const (
	nRows    = 100000
	mask31   = 2147483647
	maxCells = 1048576
)

func lcg(state int64) int64 {
	return (state*1103515245 + 12345) & mask31
}

type dtype int

const (
	dString dtype = iota
	dInt
	dFloat
)

// column holds one typed column. valid is nil when every value is present.
type column struct {
	name     string
	dtype    dtype
	nullable bool
	strs     []string
	ints     []int64
	floats   []float64
	valid    []bool
}

func (c *column) len() int {
	switch c.dtype {
	case dString:
		return len(c.strs)
	case dInt:
		return len(c.ints)
	default:
		return len(c.floats)
	}
}

func (c *column) present(i int) bool { return c.valid == nil || c.valid[i] }

func stringSeries(name string, values []string) *column {
	return &column{name: name, dtype: dString, strs: values}
}

func intSeries(name string, values []int64) *column {
	return &column{name: name, dtype: dInt, ints: values}
}

func floatSeries(name string, values []float64) *column {
	return &column{name: name, dtype: dFloat, floats: values}
}

func nullableFloats(name string, values []float64, valid []bool) *column {
	return &column{name: name, dtype: dFloat, nullable: true, floats: values, valid: valid}
}

func nullableInts(name string, values []int64, valid []bool) *column {
	return &column{name: name, dtype: dInt, nullable: true, ints: values, valid: valid}
}

type dataFrame struct {
	columns []*column
	rows    int
}

// trustedFrame checks the shape of columns derived from validated frames.
func trustedFrame(cols []*column) (*dataFrame, error) {
	if len(cols) == 0 || len(cols) > 64 {
		return nil, errors.New("expected 1..64 columns")
	}
	n := cols[0].len()
	if n > maxCells/len(cols) {
		return nil, errors.New("table exceeds 1048576 cells")
	}
	seen := make(map[string]bool, len(cols))
	for _, c := range cols {
		if c.len() != n {
			return nil, errors.New("column length mismatch: " + c.name)
		}
		if seen[c.name] {
			return nil, errors.New("duplicate column: " + c.name)
		}
		seen[c.name] = true
	}
	return &dataFrame{columns: cols, rows: n}, nil
}

// frame also rejects missing values in required columns and non-finite floats.
func frame(cols []*column) (*dataFrame, error) {
	for _, c := range cols {
		for i := 0; i < c.len(); i++ {
			if !c.present(i) {
				if !c.nullable {
					return nil, errors.New("null in required column: " + c.name)
				}
			} else if c.dtype == dFloat && (math.IsNaN(c.floats[i]) || math.IsInf(c.floats[i], 0)) {
				return nil, errors.New("non-finite value: " + c.name)
			}
		}
	}
	return trustedFrame(cols)
}

func (df *dataFrame) column(name string) (*column, error) {
	for _, c := range df.columns {
		if c.name == name {
			return c, nil
		}
	}
	return nil, errors.New("unknown column: " + name)
}

func (df *dataFrame) intValues(name string) ([]int64, error) {
	c, err := df.column(name)
	if err != nil {
		return nil, err
	}
	if c.dtype != dInt {
		return nil, errors.New("expected Int column: " + name)
	}
	out := make([]int64, len(c.ints))
	for i, v := range c.ints {
		if !c.present(i) {
			return nil, errors.New("null in column: " + name)
		}
		out[i] = v
	}
	return out, nil
}

// gather copies the rows at indices into a new column.
func gather(c *column, indices []int) *column {
	out := &column{name: c.name, dtype: c.dtype, nullable: c.nullable}
	switch c.dtype {
	case dString:
		out.strs = make([]string, len(indices))
		for k, i := range indices {
			out.strs[k] = c.strs[i]
		}
	case dInt:
		out.ints = make([]int64, len(indices))
		for k, i := range indices {
			out.ints[k] = c.ints[i]
		}
	case dFloat:
		out.floats = make([]float64, len(indices))
		for k, i := range indices {
			out.floats[k] = c.floats[i]
		}
	}
	if c.valid != nil {
		out.valid = make([]bool, len(indices))
		for k, i := range indices {
			out.valid[k] = c.valid[i]
		}
	}
	return out
}

// outerGather is gather where a negative index produces a null.
func outerGather(c *column, indices []int) *column {
	out := &column{name: c.name, dtype: c.dtype, nullable: true, valid: make([]bool, len(indices))}
	switch c.dtype {
	case dString:
		out.strs = make([]string, len(indices))
	case dInt:
		out.ints = make([]int64, len(indices))
	case dFloat:
		out.floats = make([]float64, len(indices))
	}
	for k, i := range indices {
		if i < 0 || !c.present(i) {
			continue
		}
		out.valid[k] = true
		switch c.dtype {
		case dString:
			out.strs[k] = c.strs[i]
		case dInt:
			out.ints[k] = c.ints[i]
		case dFloat:
			out.floats[k] = c.floats[i]
		}
	}
	return out
}

func filter(df *dataFrame, mask []bool) (*dataFrame, error) {
	if len(mask) != df.rows {
		return nil, errors.New("filter length mismatch")
	}
	var indices []int
	for i, keep := range mask {
		if keep {
			indices = append(indices, i)
		}
	}
	cols := make([]*column, len(df.columns))
	for k, c := range df.columns {
		cols[k] = gather(c, indices)
	}
	return trustedFrame(cols)
}

func stringKey(df *dataFrame, name string) (*column, error) {
	c, err := df.column(name)
	if err != nil {
		return nil, err
	}
	if c.dtype != dString {
		return nil, errors.New("expected String key")
	}
	return c, nil
}

func innerJoin(left, right *dataFrame, key string) (*dataFrame, error) {
	return join(left, right, key, false)
}

func leftJoin(left, right *dataFrame, key string) (*dataFrame, error) {
	return join(left, right, key, true)
}

func join(left, right *dataFrame, key string, outer bool) (*dataFrame, error) {
	lc, err := stringKey(left, key)
	if err != nil {
		return nil, err
	}
	rc, err := stringKey(right, key)
	if err != nil {
		return nil, err
	}
	width := len(left.columns) + len(right.columns) - 1
	if width > 64 {
		return nil, errors.New("too many joined columns")
	}
	for _, c := range right.columns {
		if c.name == key {
			continue
		}
		if _, err := left.column(c.name); err == nil {
			return nil, errors.New("duplicate column: " + c.name)
		}
	}
	index := make(map[string][]int, rc.len())
	for j, k := range rc.strs {
		if rc.present(j) {
			index[k] = append(index[k], j)
		}
	}
	n := 0
	limit := maxCells / width
	for i, k := range lc.strs {
		m := 0
		if lc.present(i) {
			m = len(index[k])
		}
		if m == 0 && outer {
			m = 1
		}
		n += m
		if n > limit {
			return nil, errors.New("join exceeds 1048576 cells")
		}
	}
	li := make([]int, 0, n)
	ri := make([]int, 0, n)
	for i, k := range lc.strs {
		var matches []int
		if lc.present(i) {
			matches = index[k]
		}
		for _, j := range matches {
			li = append(li, i)
			ri = append(ri, j)
		}
		if outer && len(matches) == 0 {
			li = append(li, i)
			ri = append(ri, -1)
		}
	}
	out := make([]*column, 0, width)
	for _, c := range left.columns {
		out = append(out, gather(c, li))
	}
	for _, c := range right.columns {
		if c.name == key {
			continue
		}
		if outer {
			out = append(out, outerGather(c, ri))
		} else {
			out = append(out, gather(c, ri))
		}
	}
	return trustedFrame(out)
}

// sortBy is a stable sort on one column; nulls go last in either direction.
func sortBy(df *dataFrame, name string, descending bool) (*dataFrame, error) {
	c, err := df.column(name)
	if err != nil {
		return nil, err
	}
	present := make([]int, 0, df.rows)
	var nulls []int
	for i := 0; i < df.rows; i++ {
		if c.present(i) {
			present = append(present, i)
		} else {
			nulls = append(nulls, i)
		}
	}
	var less func(a, b int) bool
	switch c.dtype {
	case dString:
		less = func(a, b int) bool { return c.strs[present[a]] < c.strs[present[b]] }
	case dInt:
		less = func(a, b int) bool { return c.ints[present[a]] < c.ints[present[b]] }
	case dFloat:
		less = func(a, b int) bool { return c.floats[present[a]] < c.floats[present[b]] }
	}
	if descending {
		sort.SliceStable(present, func(a, b int) bool { return less(b, a) })
	} else {
		sort.SliceStable(present, less)
	}
	ids := append(present, nulls...)
	cols := make([]*column, len(df.columns))
	for k, col := range df.columns {
		cols[k] = gather(col, ids)
	}
	return trustedFrame(cols)
}

type groups struct {
	source  *dataFrame
	key     *column
	buckets []int // group number per row, -1 for a missing key
	size    int
}

func groupBy(df *dataFrame, key string) (*groups, error) {
	c, err := stringKey(df, key)
	if err != nil {
		return nil, err
	}
	index := make(map[string]int)
	var firstVals []string
	buckets := make([]int, df.rows)
	for i, k := range c.strs {
		if !c.present(i) {
			buckets[i] = -1
			continue
		}
		b, ok := index[k]
		if !ok {
			b = len(firstVals)
			if b >= maxCells/2 {
				return nil, errors.New("aggregate exceeds 1048576 cells")
			}
			index[k] = b
			firstVals = append(firstVals, k)
		}
		buckets[i] = b
	}
	return &groups{source: df, key: stringSeries(key, firstVals), buckets: buckets, size: len(firstVals)}, nil
}

type aggregateOp int

const (
	opSum aggregateOp = iota
	opCount
	opMin
	opMax
	opMean
)

func addInt(a, b int64) (int64, bool) {
	s := a + b
	if (b > 0 && s < a) || (b < 0 && s > a) {
		return 0, false
	}
	return s, true
}

// runningMean is std.data's incremental mean update.
func runningMean(old, x float64, n int) float64 {
	fn := float64(n)
	if (x < 0) != (old < 0) {
		return float64(old*(1-1/fn)) + x/fn
	}
	return old + (x-old)/fn
}

func aggregateColumn(g *groups, name string, op aggregateOp) (*column, error) {
	c, err := g.source.column(name)
	if err != nil {
		return nil, err
	}
	if c.dtype != dInt && c.dtype != dFloat {
		return nil, errors.New("expected Int or F64 measure")
	}
	sz := g.size
	if op == opCount {
		counts := make([]int64, sz)
		for i, j := range g.buckets {
			if j >= 0 && c.present(i) {
				counts[j]++
			}
		}
		return intSeries(name, counts), nil
	}
	has := make([]bool, sz)
	if op == opMean {
		counts := make([]int, sz)
		means := make([]float64, sz)
		for i, j := range g.buckets {
			if j < 0 || !c.present(i) {
				continue
			}
			var x float64
			if c.dtype == dInt {
				x = float64(c.ints[i])
			} else {
				x = c.floats[i]
			}
			counts[j]++
			old := x
			if has[j] {
				old = means[j]
			}
			means[j] = runningMean(old, x, counts[j])
			has[j] = true
		}
		return nullableFloats(name, means, has), nil
	}
	if c.dtype == dInt {
		whole := make([]int64, sz)
		for i, j := range g.buckets {
			if j < 0 || !c.present(i) {
				continue
			}
			v := c.ints[i]
			switch {
			case op == opSum:
				s, ok := addInt(whole[j], v)
				if !ok {
					return nil, errors.New("integer sum overflow")
				}
				whole[j] = s
			case !has[j], op == opMax && v > whole[j], op == opMin && v < whole[j]:
				whole[j] = v
			}
			has[j] = true
		}
		return nullableInts(name, whole, has), nil
	}
	acc := make([]float64, sz)
	for i, j := range g.buckets {
		if j < 0 || !c.present(i) {
			continue
		}
		x := c.floats[i]
		switch {
		case op == opSum:
			acc[j] += x
		case !has[j], op == opMax && x > acc[j], op == opMin && x < acc[j]:
			acc[j] = x
		}
		has[j] = true
	}
	return nullableFloats(name, acc, has), nil
}

func aggregate(g *groups, name string, op aggregateOp) (*dataFrame, error) {
	col, err := aggregateColumn(g, name, op)
	if err != nil {
		return nil, err
	}
	return frame([]*column{g.key, col})
}

func groupMean(df *dataFrame, key, measure string) (*dataFrame, error) {
	g, err := groupBy(df, key)
	if err != nil {
		return nil, err
	}
	return aggregate(g, measure, opMean)
}

func buildFactTable(n int) (*dataFrame, error) {
	s := int64(42)
	id1 := make([]string, 0, n)
	id2 := make([]string, 0, n)
	id3 := make([]string, 0, n)
	v1 := make([]int64, 0, n)
	v3 := make([]float64, 0, n)
	v3Valid := make([]bool, 0, n)
	highCard := int64(1)
	if n/100 > 0 {
		highCard = int64(n / 100)
	}
	for i := 0; i < n; i++ {
		s = lcg(s)
		id1 = append(id1, "id"+strconv.FormatInt(s%100, 10))
		s = lcg(s)
		id2 = append(id2, "id"+strconv.FormatInt(s%100, 10))
		s = lcg(s)
		id3 = append(id3, "id"+strconv.FormatInt(s%highCard, 10))
		s = lcg(s)
		v1 = append(v1, s%5+1)
		s = lcg(s)
		if i%20 == 0 {
			v3 = append(v3, 0)
			v3Valid = append(v3Valid, false)
		} else {
			v3 = append(v3, float64(s%10000)/100.0)
			v3Valid = append(v3Valid, true)
		}
	}
	return frame([]*column{
		stringSeries("id1", id1),
		stringSeries("id2", id2),
		stringSeries("id3", id3),
		intSeries("v1", v1),
		nullableFloats("v3", v3, v3Valid),
	})
}

func buildDimTable(keyCol string, count int, valCol string) (*dataFrame, error) {
	keys := make([]string, 0, count)
	vals := make([]float64, 0, count)
	for i := 0; i < count; i++ {
		keys = append(keys, "id"+strconv.Itoa(i))
		vals = append(vals, float64(i)*1.5+0.5)
	}
	return frame([]*column{stringSeries(keyCol, keys), floatSeries(valCol, vals)})
}

func ms(start time.Time) string {
	return strconv.FormatFloat(float64(time.Since(start).Nanoseconds())/1.0e6, 'f', 2, 64)
}

func assert(cond bool, what string) {
	if !cond {
		panic("assertion failed: " + what)
	}
}

func run() error {
	fmt.Printf("H2Oai db-benchmark Subset (Go, N=%d rows)\n", nRows)

	tGen := time.Now()
	df, err := buildFactTable(nRows)
	if err != nil {
		return err
	}
	dimSmall, err := buildDimTable("id1", 100, "w1")
	if err != nil {
		return err
	}
	dimHalf, err := buildDimTable("id2", 50, "w2")
	if err != nil {
		return err
	}
	fmt.Printf("data generation: %s ms (rows=%d)\n", ms(tGen), df.rows)

	// Q1: sum(v1) by id1 (100 groups)
	t1 := time.Now()
	g1, err := groupBy(df, "id1")
	if err != nil {
		return err
	}
	q1, err := aggregate(g1, "v1", opSum)
	if err != nil {
		return err
	}
	q1ms := ms(t1)
	assert(q1.rows == 100, "q1.rows == 100")
	fmt.Printf("Q1 groupby(id1) sum(v1):                  %s ms (groups=%d)\n", q1ms, q1.rows)

	// Q2: mean(v3) by id2 (100 groups, nullable F64)
	t2 := time.Now()
	g2, err := groupBy(df, "id2")
	if err != nil {
		return err
	}
	q2, err := aggregate(g2, "v3", opMean)
	if err != nil {
		return err
	}
	q2ms := ms(t2)
	assert(q2.rows == 100, "q2.rows == 100")
	fmt.Printf("Q2 groupby(id2) mean(v3, nullable):       %s ms (groups=%d)\n", q2ms, q2.rows)

	// Q3: high-cardinality groupby(id3) sum(v1), mean(v3), count(v1)
	t3 := time.Now()
	g3, err := groupBy(df, "id3")
	if err != nil {
		return err
	}
	q3Sum, err := aggregate(g3, "v1", opSum)
	if err != nil {
		return err
	}
	q3Mean, err := aggregate(g3, "v3", opMean)
	if err != nil {
		return err
	}
	q3Cnt, err := aggregate(g3, "v1", opCount)
	if err != nil {
		return err
	}
	q3ms := ms(t3)
	assert(q3Sum.rows == q3Mean.rows && q3Sum.rows == q3Cnt.rows, "q3 row counts agree")
	fmt.Printf("Q3 groupby(id3, high-card) sum/mean/cnt:  %s ms (groups=%d)\n", q3ms, q3Sum.rows)

	// Q4: groupby(id1) max(v3) + sort descending
	t4 := time.Now()
	q4Max, err := aggregate(g1, "v3", opMax)
	if err != nil {
		return err
	}
	q4Sorted, err := sortBy(q4Max, "v3", true)
	if err != nil {
		return err
	}
	q4ms := ms(t4)
	assert(q4Sorted.rows == 100, "q4_sorted.rows == 100")
	fmt.Printf("Q4 groupby(id1) max(v3) + sort_by desc:   %s ms\n", q4ms)

	// J1: inner_join(df, dim_small, "id1") -> 6 cols * 100k = 600k cells
	t5 := time.Now()
	j1, err := innerJoin(df, dimSmall, "id1")
	if err != nil {
		return err
	}
	j1ms := ms(t5)
	assert(j1.rows == nRows, "j1.rows == N_ROWS")
	fmt.Printf("J1 inner_join(100k x 100 on id1):         %s ms (rows=%d)\n", j1ms, j1.rows)

	// J2: left_join(df, dim_half, "id2") -> unmatched keys become null
	t6 := time.Now()
	j2, err := leftJoin(df, dimHalf, "id2")
	if err != nil {
		return err
	}
	j2ms := ms(t6)
	assert(j2.rows == nRows, "j2.rows == N_ROWS")
	fmt.Printf("J2 left_join(100k x 50 on id2):           %s ms (rows=%d)\n", j2ms, j2.rows)

	// F1: filter(v1 >= 3) + group_mean(id1, v3)
	t7 := time.Now()
	v1Vals, err := df.intValues("v1")
	if err != nil {
		return err
	}
	mask := make([]bool, nRows)
	for i := 0; i < nRows; i++ {
		mask[i] = v1Vals[i] >= 3
	}
	filtered, err := filter(df, mask)
	if err != nil {
		return err
	}
	f1, err := groupMean(filtered, "id1", "v3")
	if err != nil {
		return err
	}
	f1ms := ms(t7)
	assert(f1.rows == 100, "f1.rows == 100")
	fmt.Printf("F1 filter(v1>=3) + group_mean(id1, v3):   %s ms (kept=%d)\n", f1ms, filtered.rows)
	return nil
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
