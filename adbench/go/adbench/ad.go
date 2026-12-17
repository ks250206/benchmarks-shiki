package main

// A small tape-based reverse-mode automatic differentiation engine.
//
// Every operation on a Var appends one node to the Tape holding its value,
// up to two parent node indices and the local partial derivatives with respect
// to those parents. One backward sweep over the tape accumulates adjoints
// (valueAndGrad).
//
// The Hessian-vector product (hvp) is exact and uses the same recorded tape in
// forward-over-reverse fashion: a forward sweep propagates tangents seeded with
// the direction v, then a reverse sweep propagates dual adjoints
// (adjoint, adjoint tangent). The tangent of each local partial derivative is
// derived from the node's operation kind, so the adjoint tangents of the
// inputs are H*v. Like Shiki's hvp, this evaluates the function only once.

import (
	"fmt"
	"math"
)

// Operation kinds. The kind tells the HVP sweep how a node's local partial
// derivatives change along the tangent direction.
const (
	opLeaf   uint8 = iota // input or constant: no parents
	opLinear              // constant partials: add, sub, neg, scaling by a constant
	opMul                 // a * b
	opDiv                 // a / b
	opRecip               // c / a for a constant c
	opExp
	opLog
	opSin
	opCos
	opSqrt
	opTanh
)

type node struct {
	op     uint8
	a, b   int32   // parent indices, -1 if absent
	da, db float64 // local partials d(node)/d(a), d(node)/d(b)
	val    float64
}

// Tape records the operations of one function evaluation.
type Tape struct {
	nodes []node
}

// Var is a value recorded on a Tape.
type Var struct {
	t *Tape
	i int32
}

func newTape(p []float64) (*Tape, []Var) {
	t := &Tape{nodes: make([]node, 0, 4096)}
	xs := make([]Var, len(p))
	for i, x := range p {
		xs[i] = t.Const(x)
	}
	return t, xs
}

func (t *Tape) push(val float64, op uint8, a int32, da float64, b int32, db float64) Var {
	t.nodes = append(t.nodes, node{op: op, a: a, b: b, da: da, db: db, val: val})
	return Var{t, int32(len(t.nodes) - 1)}
}

// Const records a leaf (an input or a constant).
func (t *Tape) Const(c float64) Var { return t.push(c, opLeaf, -1, 0, -1, 0) }

// Val returns the primal value.
func (x Var) Val() float64 { return x.t.nodes[x.i].val }

// Add returns x + y.
func (x Var) Add(y Var) Var { return x.t.push(x.Val()+y.Val(), opLinear, x.i, 1, y.i, 1) }

// Sub returns x - y.
func (x Var) Sub(y Var) Var { return x.t.push(x.Val()-y.Val(), opLinear, x.i, 1, y.i, -1) }

// Mul returns x * y.
func (x Var) Mul(y Var) Var {
	xv, yv := x.Val(), y.Val()
	return x.t.push(xv*yv, opMul, x.i, yv, y.i, xv)
}

// Div returns x / y.
func (x Var) Div(y Var) Var {
	xv, yv := x.Val(), y.Val()
	q := xv / yv
	return x.t.push(q, opDiv, x.i, 1/yv, y.i, -q/yv)
}

// Neg returns -x.
func (x Var) Neg() Var { return x.t.push(-x.Val(), opLinear, x.i, -1, -1, 0) }

// AddC returns x + c.
func (x Var) AddC(c float64) Var { return x.t.push(x.Val()+c, opLinear, x.i, 1, -1, 0) }

// SubC returns x - c.
func (x Var) SubC(c float64) Var { return x.t.push(x.Val()-c, opLinear, x.i, 1, -1, 0) }

// SubFrom returns c - x.
func (x Var) SubFrom(c float64) Var { return x.t.push(c-x.Val(), opLinear, x.i, -1, -1, 0) }

// MulC returns x * c.
func (x Var) MulC(c float64) Var { return x.t.push(x.Val()*c, opLinear, x.i, c, -1, 0) }

// DivC returns x / c.
func (x Var) DivC(c float64) Var { return x.t.push(x.Val()/c, opLinear, x.i, 1/c, -1, 0) }

// Recip returns 1 / x.
func (x Var) Recip() Var {
	xv := x.Val()
	y := 1 / xv
	return x.t.push(y, opRecip, x.i, -y/xv, -1, 0)
}

// Exp returns e^x.
func (x Var) Exp() Var {
	y := math.Exp(x.Val())
	return x.t.push(y, opExp, x.i, y, -1, 0)
}

// Log returns the natural logarithm of x.
func (x Var) Log() Var {
	xv := x.Val()
	return x.t.push(math.Log(xv), opLog, x.i, 1/xv, -1, 0)
}

// Sin returns sin(x).
func (x Var) Sin() Var {
	xv := x.Val()
	return x.t.push(math.Sin(xv), opSin, x.i, math.Cos(xv), -1, 0)
}

// Cos returns cos(x).
func (x Var) Cos() Var {
	xv := x.Val()
	return x.t.push(math.Cos(xv), opCos, x.i, -math.Sin(xv), -1, 0)
}

// Sqrt returns the square root of x.
func (x Var) Sqrt() Var {
	y := math.Sqrt(x.Val())
	return x.t.push(y, opSqrt, x.i, 0.5/y, -1, 0)
}

// Tanh returns tanh(x).
func (x Var) Tanh() Var {
	y := math.Tanh(x.Val())
	return x.t.push(y, opTanh, x.i, 1-y*y, -1, 0)
}

func finite(x float64) bool { return !math.IsNaN(x) && !math.IsInf(x, 0) }

func allFinite(xs []float64) bool {
	for _, x := range xs {
		if !finite(x) {
			return false
		}
	}
	return true
}

// gradient runs one backward sweep from y and returns d(y)/d(input) for the
// first n nodes, which are the inputs.
func (t *Tape) gradient(y Var, n int) []float64 {
	nodes := t.nodes
	adj := make([]float64, len(nodes))
	adj[y.i] = 1
	for i := int(y.i); i >= 0; i-- {
		nd := &nodes[i]
		if nd.a < 0 {
			continue
		}
		g := adj[i]
		adj[nd.a] += g * nd.da
		if nd.b >= 0 {
			adj[nd.b] += g * nd.db
		}
	}
	return adj[:n:n]
}

// valueAndGrad records f at p and returns f(p) and its gradient.
func valueAndGrad(p []float64, f func(*Tape, []Var) Var) (float64, []float64, error) {
	t, xs := newTape(p)
	y := f(t, xs)
	val := y.Val()
	grad := t.gradient(y, len(p))
	if !finite(val) || !allFinite(grad) {
		return 0, nil, fmt.Errorf("value_and_grad: non-finite result")
	}
	return val, grad, nil
}

// hvp returns the exact Hessian-vector product H(p)*v of f.
func hvp(p, v []float64, f func(*Tape, []Var) Var) ([]float64, error) {
	if len(v) != len(p) {
		return nil, fmt.Errorf("hvp: direction length %d does not match input length %d", len(v), len(p))
	}
	t, xs := newTape(p)
	y := f(t, xs)
	nodes := t.nodes
	n := len(nodes)

	// Forward sweep: tangents along v (constants have tangent 0).
	tan := make([]float64, n)
	copy(tan, v)
	for i := len(p); i < n; i++ {
		nd := &nodes[i]
		if nd.a < 0 {
			continue
		}
		d := nd.da * tan[nd.a]
		if nd.b >= 0 {
			d += nd.db * tan[nd.b]
		}
		tan[i] = d
	}

	// Reverse sweep over dual adjoints (adj, adjDot).
	adj := make([]float64, n)
	adjDot := make([]float64, n)
	adj[y.i] = 1
	for i := int(y.i); i >= 0; i-- {
		nd := &nodes[i]
		if nd.a < 0 {
			continue
		}
		// Tangents of the local partials nd.da and nd.db.
		var dda, ddb float64
		switch nd.op {
		case opMul:
			dda, ddb = tan[nd.b], tan[nd.a]
		case opDiv:
			vb := nodes[nd.b].val
			dda = -tan[nd.b] / (vb * vb)
			ddb = -tan[i]/vb + nd.val*tan[nd.b]/(vb*vb)
		case opRecip:
			xv := nodes[nd.a].val
			dda = -tan[i]/xv + nd.val*tan[nd.a]/(xv*xv)
		case opExp:
			dda = tan[i]
		case opLog:
			xv := nodes[nd.a].val
			dda = -tan[nd.a] / (xv * xv)
		case opSin, opCos:
			dda = -nd.val * tan[nd.a]
		case opSqrt:
			dda = -0.5 * tan[i] / (nd.val * nd.val)
		case opTanh:
			dda = -2 * nd.val * tan[i]
		}
		g, gd := adj[i], adjDot[i]
		adj[nd.a] += g * nd.da
		adjDot[nd.a] += gd*nd.da + g*dda
		if nd.b >= 0 {
			adj[nd.b] += g * nd.db
			adjDot[nd.b] += gd*nd.db + g*ddb
		}
	}
	hv := adjDot[:len(p):len(p)]
	if !allFinite(hv) {
		return nil, fmt.Errorf("hvp: non-finite result")
	}
	return hv, nil
}
