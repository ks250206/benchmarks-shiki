// One Billion Row Challenge (1BRC) in Go: the Go reference for 1brc/onebrc.shiki.
//
//   - Streams the file through a bufio.Scanner with a 1 MiB buffer.
//   - Parses temperatures directly into integer tenths (e.g. "-12.3" -> -123).
//   - Aggregates min / mean / max per station in a map, then prints the
//     stations in byte order (Shiki's Map is ordered by key).
//
// Usage: onebrc [path] [--full]   (path defaults to measurements.txt)
package main

import (
	"bufio"
	"bytes"
	"errors"
	"fmt"
	"math"
	"os"
	"sort"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"
)

type stats struct {
	min, max, sum, count int64
}

// parseTenths parses an ASCII decimal temperature with one fractional digit
// into tenths: "-12.3" -> -123, "4.5" -> 45, "0.0" -> 0.
func parseTenths(b []byte) int64 {
	neg := false
	if len(b) > 0 && b[0] == '-' {
		neg = true
		b = b[1:]
	}
	var val int64
	for _, c := range b {
		if c != '.' {
			val = val*10 + int64(c-'0')
		}
	}
	if neg {
		return -val
	}
	return val
}

func formatTenths(tenths int64) string {
	sign := ""
	if tenths < 0 {
		sign = "-"
		tenths = -tenths
	}
	return sign + strconv.FormatInt(tenths/10, 10) + "." + strconv.FormatInt(tenths%10, 10)
}

// formatMean rounds the mean in tenths half away from zero, as Shiki's F64.round does.
func formatMean(sum, count int64) string {
	meanTenths := math.Round(float64(sum)/float64(count)) / 10.0
	return strconv.FormatFloat(meanTenths, 'f', 1, 64)
}

// aggregate streams the file and folds every "station;temperature" line into the map.
func aggregate(path string) (map[string]*stats, int, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, 0, err
	}
	defer f.Close()
	table := make(map[string]*stats)
	rows := 0
	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 1<<20), math.MaxInt32)
	for sc.Scan() {
		line := sc.Bytes() // without the trailing "\n" or "\r\n"
		semi := bytes.LastIndexByte(line, ';')
		if semi <= 0 {
			continue
		}
		name := line[:semi]
		temp := parseTenths(line[semi+1:])
		if st := table[string(name)]; st != nil {
			if temp < st.min {
				st.min = temp
			}
			if temp > st.max {
				st.max = temp
			}
			st.sum += temp
			st.count++
		} else {
			if !utf8.Valid(name) {
				return nil, 0, errors.New("invalid UTF-8 station name")
			}
			table[string(name)] = &stats{min: temp, max: temp, sum: temp, count: 1}
		}
		rows++
	}
	return table, rows, sc.Err()
}

func run() error {
	args := os.Args[1:]
	path := "measurements.txt"
	if len(args) > 0 {
		path = args[0]
	}
	printAll := len(args) > 1 && args[1] == "--full"

	start := time.Now()
	table, rows, err := aggregate(path)
	if err != nil {
		return err
	}
	elapsed := time.Since(start).Seconds()

	names := make([]string, 0, len(table))
	for name := range table {
		names = append(names, name)
	}
	sort.Strings(names)
	parts := make([]string, len(names))
	for i, name := range names {
		st := table[name]
		parts[i] = name + "=" + formatTenths(st.min) + "/" + formatMean(st.sum, st.count) + "/" + formatTenths(st.max)
	}

	if printAll {
		fmt.Println("{" + strings.Join(parts, ", ") + "}")
	} else {
		preview := parts[:min(5, len(parts))]
		fmt.Println("{" + strings.Join(preview, ", ") + ", ...} (" + strconv.Itoa(len(parts)) + " stations)")
	}
	rate := 0.0
	if elapsed > 0 {
		rate = float64(rows) / elapsed
	}
	fmt.Println("1BRC: " + strconv.Itoa(rows) + " rows in " + strconv.FormatFloat(elapsed, 'f', 3, 64) +
		" s (" + strconv.FormatFloat(rate, 'f', 0, 64) + " rows/s)")
	return nil
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
