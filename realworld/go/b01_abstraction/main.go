package main

import (
	"errors"
	"fmt"
	"iter"
	"slices"
	"time"
)

const mask int64 = 0x7FFFFFFF

type Order struct {
	id          int64
	price       int64
	qty         int64
	discountBps int64
	category    int64
}

type TaxRule interface {
	Compute(subtotal int64) int64
}

type StandardTax struct{ rateBps int64 }
type ReducedTax struct{ rateBps, cap int64 }
type ExemptTax struct{ fee int64 }

func (t StandardTax) Compute(subtotal int64) int64 {
	return (subtotal * t.rateBps) / 10000
}

func (t ReducedTax) Compute(subtotal int64) int64 {
	v := (subtotal * t.rateBps) / 10000
	if v > t.cap {
		return t.cap
	}
	return v
}

func (t ExemptTax) Compute(subtotal int64) int64 {
	if subtotal > 0 {
		return t.fee
	}
	return 0
}

func makeOrders(n int) []Order {
	out := make([]Order, 0, n)
	var s int64 = 246353424
	for i := int64(0); i < int64(n); i++ {
		s = (s*1103515245 + 12345) & mask
		price := (s % 20000) - 500
		s = (s*1103515245 + 12345) & mask
		qty := (s % 12) - 1
		s = (s*1103515245 + 12345) & mask
		disc := s % 2500
		cat := i % 3
		out = append(out, Order{id: i, price: price, qty: qty, discountBps: disc, category: cat})
	}
	return out
}

func calcTaxConcrete(cat, subtotal int64) int64 {
	if cat == 0 {
		return (subtotal * 1000) / 10000
	} else if cat == 1 {
		t := (subtotal * 800) / 10000
		if t > 5000 {
			return 5000
		}
		return t
	}
	if subtotal > 0 {
		return 150
	}
	return 0
}

func runLoopConcrete(orders []Order) int64 {
	var acc int64
	for i := range orders {
		o := orders[i]
		if o.price > 0 && o.qty > 0 {
			raw := o.price * o.qty
			discounted := raw - (raw*o.discountBps)/10000
			total := discounted + calcTaxConcrete(o.category, discounted)
			acc = (acc + total + o.id) & mask
		}
	}
	return acc
}

var (
	errBadPrice = errors.New("bad price")
	errBadQty   = errors.New("bad qty")
)

func checkPositive(v int64, err error) (int64, error) {
	if v > 0 {
		return v, nil
	}
	return 0, err
}

func validateAndPrice(o Order) (int64, error) {
	p, err := checkPositive(o.price, errBadPrice)
	if err != nil {
		return 0, err
	}
	q, err := checkPositive(o.qty, errBadQty)
	if err != nil {
		return 0, err
	}
	raw := p * q
	discounted := raw - (raw*o.discountBps)/10000
	return discounted + calcTaxConcrete(o.category, discounted) + o.id, nil
}

func filterSeq[T any](seq iter.Seq[T], pred func(T) bool) iter.Seq[T] {
	return func(yield func(T) bool) {
		for v := range seq {
			if pred(v) {
				if !yield(v) {
					return
				}
			}
		}
	}
}

func mapSeq[T, U any](seq iter.Seq[T], fn func(T) U) iter.Seq[U] {
	return func(yield func(U) bool) {
		for v := range seq {
			if !yield(fn(v)) {
				return
			}
		}
	}
}

func runIterResult(orders []Order) int64 {
	seq := slices.Values(orders)
	filtered := filterSeq(seq, func(o Order) bool { return o.price > 0 && o.qty > 0 })
	mapped := mapSeq(filtered, func(o Order) int64 {
		v, err := validateAndPrice(o)
		if err != nil {
			return 0
		}
		return v
	})
	var acc int64
	for v := range mapped {
		acc = (acc + v) & mask
	}
	return acc
}

func runDynTrait(orders []Order, rules []TaxRule) int64 {
	var acc int64
	for i := range orders {
		o := orders[i]
		if o.price > 0 && o.qty > 0 {
			raw := o.price * o.qty
			discounted := raw - (raw*o.discountBps)/10000
			tax := rules[o.category].Compute(discounted)
			acc = (acc + discounted + tax + o.id) & mask
		}
	}
	return acc
}

func medianMs(samples []int64) float64 {
	slices.Sort(samples)
	return float64(samples[len(samples)/2]) / 1e6
}

func main() {
	orders := makeOrders(400000)
	rules := []TaxRule{
		StandardTax{rateBps: 1000},
		ReducedTax{rateBps: 800, cap: 5000},
		ExemptTax{fee: 150},
	}

	_ = runLoopConcrete(orders)
	_ = runIterResult(orders)
	_ = runDynTrait(orders, rules)

	t1a := make([]int64, 0, 5)
	var c1a int64
	for range 5 {
		s0 := time.Now()
		c1a = runLoopConcrete(orders)
		t1a = append(t1a, time.Since(s0).Nanoseconds())
	}

	t1b := make([]int64, 0, 5)
	var c1b int64
	for range 5 {
		s0 := time.Now()
		c1b = runIterResult(orders)
		t1b = append(t1b, time.Since(s0).Nanoseconds())
	}

	t1c := make([]int64, 0, 5)
	var c1c int64
	for range 5 {
		s0 := time.Now()
		c1c = runDynTrait(orders, rules)
		t1c = append(t1c, time.Since(s0).Nanoseconds())
	}

	fmt.Printf("RESULT 1A_loop_concrete checksum=%d median_ms=%.6f\n", c1a, medianMs(t1a))
	fmt.Printf("RESULT 1B_iter_result checksum=%d median_ms=%.6f\n", c1b, medianMs(t1b))
	fmt.Printf("RESULT 1C_dyn_trait checksum=%d median_ms=%.6f\n", c1c, medianMs(t1c))
}
