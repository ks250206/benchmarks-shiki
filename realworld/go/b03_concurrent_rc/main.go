package main

import (
	"fmt"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
)

const mask int64 = 0x7FFFFFFF

type ConfigEntry struct {
	key    string
	weight int64
	tag    string
}

type RespTree struct {
	isBranch bool
	val      int64
	str      string
	left     *RespTree
	right    *RespTree
}

func makeSharedConfig() []ConfigEntry {
	cfg := make([]ConfigEntry, 0, 512)
	for i := int64(0); i < 512; i++ {
		cfg = append(cfg, ConfigEntry{
			key:    "cfg_item_" + strconv.FormatInt(i, 10),
			weight: (i*17 + 13) % 1000,
			tag:    "tier_" + strconv.FormatInt(i%7, 10),
		})
	}
	return cfg
}

func buildTree(seed int64, depth int) *RespTree {
	if depth == 0 {
		return &RespTree{
			isBranch: false,
			val:      seed & 1023,
			str:      "v" + strconv.FormatInt(seed&63, 10),
		}
	}
	l := buildTree((seed*31+7)&mask, depth-1)
	r := buildTree((seed*37+11)&mask, depth-1)
	return &RespTree{
		isBranch: true,
		val:      seed & 255,
		left:     l,
		right:    r,
	}
}

func sumTree(t *RespTree) int64 {
	if !t.isBranch {
		return (t.val + int64(len(t.str))) & mask
	}
	return (t.val + sumTree(t.left) + sumTree(t.right)) & mask
}

func processJob(cfg []ConfigEntry, jobID int64) int64 {
	var acc int64
	var buf strings.Builder
	buf.Grow(128)
	for k := int64(0); k < 24; k++ {
		idx := (jobID*13 + k*7) & 511
		e := cfg[idx]
		acc = (acc + e.weight*(k+1) + int64(len(e.key)) + int64(len(e.tag))) & mask
		if k < 4 {
			buf.WriteString(e.tag)
		}
	}
	tr := buildTree(jobID+1, 6)
	return (acc + sumTree(tr) + int64(buf.Len())) & mask
}

func runWorker(cfg []ConfigEntry, workerID, numWorkers, totalJobs int64) int64 {
	var acc int64
	for j := workerID; j < totalJobs; j += numWorkers {
		acc = (acc + processJob(cfg, j)) & mask
	}
	return acc
}

func runSingle(cfg []ConfigEntry, totalJobs int64) int64 {
	var acc int64
	for j := int64(0); j < totalJobs; j++ {
		acc = (acc + processJob(cfg, j)) & mask
	}
	return acc
}

func medianMs(samples []int64) float64 {
	slices.Sort(samples)
	return float64(samples[len(samples)/2]) / 1e6
}

func main() {
	cfg := makeSharedConfig()
	const totalJobs int64 = 8000

	_ = runSingle(cfg, 400)

	tSingle := make([]int64, 0, 3)
	var cSingle int64
	for range 3 {
		s0 := time.Now()
		cSingle = runSingle(cfg, totalJobs)
		tSingle = append(tSingle, time.Since(s0).Nanoseconds())
	}

	tPar := make([]int64, 0, 3)
	var cPar int64
	for range 3 {
		s0 := time.Now()
		var parts [4]int64
		var wg sync.WaitGroup
		wg.Add(4)
		for w := int64(0); w < 4; w++ {
			go func(wid int64) {
				defer wg.Done()
				parts[wid] = runWorker(cfg, wid, 4, totalJobs)
			}(w)
		}
		wg.Wait()
		var sum int64
		for i := range 4 {
			sum = (sum + parts[i]) & mask
		}
		cPar = sum
		tPar = append(tPar, time.Since(s0).Nanoseconds())
	}

	const nReq = 500
	lats := make([]int64, 0, nReq)
	var cLat int64
	for i := int64(0); i < nReq; i++ {
		s0 := time.Now()
		tr := buildTree(i*19+3, 8)
		m := make(map[string]int64)
		for k := int64(0); k < 32; k++ {
			e := cfg[(i+k*5)&511]
			m[e.key] = e.weight + k
		}
		v := (sumTree(tr) + int64(len(m)) + m[cfg[i&511].key]) & mask
		cLat = (cLat + v) & mask
		lats = append(lats, time.Since(s0).Nanoseconds())
	}
	slices.Sort(lats)
	p50 := float64(lats[(nReq*50)/100]) / 1000.0
	p95 := float64(lats[(nReq*95)/100]) / 1000.0
	p99 := float64(lats[(nReq*99)/100]) / 1000.0
	pmax := float64(lats[nReq-1]) / 1000.0

	fmt.Printf("RESULT 3A_single_thread checksum=%d median_ms=%.6f\n", cSingle, medianMs(tSingle))
	fmt.Printf("RESULT 3A_parallel_4t checksum=%d median_ms=%.6f\n", cPar, medianMs(tPar))
	fmt.Printf("RESULT 3B_p99_drop_us checksum=%d median_ms=%.3f p95_us=%.3f p99_us=%.3f max_us=%.3f\n", cLat, p50, p95, p99, pmax)
}
