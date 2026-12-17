package main

// The three ADBench objectives. Each has a plain float64 version (timed as
// "primal" and used by the finite-difference check) and a taped version
// (differentiated). Both perform the same floating-point operations in the
// same order as adbench.shiki.

import "math"

func sigmoid(x float64) float64 {
	return 1.0 / (1.0 + math.Exp(-x))
}

func sigmoidT(x Var) Var {
	return x.Neg().Exp().AddC(1.0).Recip()
}

func logsumexp(xs []float64) float64 {
	mx := xs[0]
	for i := 1; i < len(xs); i++ {
		if xs[i] > mx {
			mx = xs[i]
		}
	}
	sum := 0.0
	for i := range xs {
		sum += math.Exp(xs[i] - mx)
	}
	return mx + math.Log(sum)
}

func logsumexpT(t *Tape, xs []Var) Var {
	mx := xs[0]
	for i := 1; i < len(xs); i++ {
		if xs[i].Val() > mx.Val() {
			mx = xs[i]
		}
	}
	sum := t.Const(0.0)
	for i := range xs {
		sum = sum.Add(xs[i].Sub(mx).Exp())
	}
	return mx.Add(sum.Log())
}

// ---------------------------------------------------------------------------
// 1. GMM (Gaussian Mixture Model)
//    params layout: [alphas (K), means (K*D), log_diag (K*D), lower_tri (K*tri)]
// ---------------------------------------------------------------------------

func gmmObjective(params, xData []float64, k, d, n int) float64 {
	tri := d * (d - 1) / 2
	offMeans := k
	offQ := offMeans + k*d
	offL := offQ + k*d

	sumQ := make([]float64, k)
	for c := 0; c < k; c++ {
		sq := 0.0
		for j := 0; j < d; j++ {
			sq += params[offQ+c*d+j]
		}
		sumQ[c] = sq
	}

	slse := 0.0
	for i := 0; i < n; i++ {
		mainTerms := make([]float64, k)
		for c := 0; c < k; c++ {
			xcentered := make([]float64, d)
			for j := 0; j < d; j++ {
				xcentered[j] = xData[i*d+j] - params[offMeans+c*d+j]
			}
			// Q * xcentered where Q = diag(exp(q)) + lower_tri(L)
			qx := make([]float64, d)
			for j := 0; j < d; j++ {
				qx[j] = math.Exp(params[offQ+c*d+j]) * xcentered[j]
			}
			lIdx := offL + c*tri
			for col := 0; col < d; col++ {
				for row := col + 1; row < d; row++ {
					qx[row] = qx[row] + params[lIdx]*xcentered[col]
					lIdx++
				}
			}
			sqnorm := 0.0
			for j := 0; j < d; j++ {
				sqnorm += qx[j] * qx[j]
			}
			mainTerms[c] = params[c] + sumQ[c] - 0.5*sqnorm
		}
		slse += logsumexp(mainTerms)
	}

	alphas := make([]float64, k)
	copy(alphas, params[:k])
	lseAlphas := logsumexp(alphas)

	// Wishart prior (gamma = 1.0, m = 0)
	wishart := 0.0
	for c := 0; c < k; c++ {
		frob := 0.0
		for j := 0; j < d; j++ {
			eq := math.Exp(params[offQ+c*d+j])
			frob += eq * eq
		}
		for t := 0; t < tri; t++ {
			lv := params[offL+c*tri+t]
			frob += lv * lv
		}
		wishart += 0.5 * frob
	}

	return slse - float64(n)*lseAlphas + wishart
}

func gmmObjectiveT(tp *Tape, params []Var, xData []float64, k, d, n int) Var {
	tri := d * (d - 1) / 2
	offMeans := k
	offQ := offMeans + k*d
	offL := offQ + k*d

	sumQ := make([]Var, k)
	for c := 0; c < k; c++ {
		sq := tp.Const(0.0)
		for j := 0; j < d; j++ {
			sq = sq.Add(params[offQ+c*d+j])
		}
		sumQ[c] = sq
	}

	slse := tp.Const(0.0)
	for i := 0; i < n; i++ {
		mainTerms := make([]Var, k)
		for c := 0; c < k; c++ {
			xcentered := make([]Var, d)
			for j := 0; j < d; j++ {
				xcentered[j] = params[offMeans+c*d+j].SubFrom(xData[i*d+j])
			}
			qx := make([]Var, d)
			for j := 0; j < d; j++ {
				qx[j] = params[offQ+c*d+j].Exp().Mul(xcentered[j])
			}
			lIdx := offL + c*tri
			for col := 0; col < d; col++ {
				for row := col + 1; row < d; row++ {
					qx[row] = qx[row].Add(params[lIdx].Mul(xcentered[col]))
					lIdx++
				}
			}
			sqnorm := tp.Const(0.0)
			for j := 0; j < d; j++ {
				sqnorm = sqnorm.Add(qx[j].Mul(qx[j]))
			}
			mainTerms[c] = params[c].Add(sumQ[c]).Sub(sqnorm.MulC(0.5))
		}
		slse = slse.Add(logsumexpT(tp, mainTerms))
	}

	alphas := make([]Var, k)
	copy(alphas, params[:k])
	lseAlphas := logsumexpT(tp, alphas)

	wishart := tp.Const(0.0)
	for c := 0; c < k; c++ {
		frob := tp.Const(0.0)
		for j := 0; j < d; j++ {
			eq := params[offQ+c*d+j].Exp()
			frob = frob.Add(eq.Mul(eq))
		}
		for t := 0; t < tri; t++ {
			lv := params[offL+c*tri+t]
			frob = frob.Add(lv.Mul(lv))
		}
		wishart = wishart.Add(frob.MulC(0.5))
	}

	return slse.Sub(lseAlphas.MulC(float64(n))).Add(wishart)
}

// ---------------------------------------------------------------------------
// 2. Bundle Adjustment (BA)
//    params layout: [cams (M*11), points (P*3), weights (O)]
// ---------------------------------------------------------------------------

func rodriguesRotate(rot, pt [3]float64) [3]float64 {
	sqtheta := rot[0]*rot[0] + rot[1]*rot[1] + rot[2]*rot[2]
	if sqtheta > 1.0e-12 {
		theta := math.Sqrt(sqtheta)
		costheta := math.Cos(theta)
		sintheta := math.Sin(theta)
		invTheta := 1.0 / theta
		w0 := rot[0] * invTheta
		w1 := rot[1] * invTheta
		w2 := rot[2] * invTheta
		// w cross pt
		c0 := w1*pt[2] - w2*pt[1]
		c1 := w2*pt[0] - w0*pt[2]
		c2 := w0*pt[1] - w1*pt[0]
		dot := (w0*pt[0] + w1*pt[1] + w2*pt[2]) * (1.0 - costheta)
		return [3]float64{
			pt[0]*costheta + c0*sintheta + w0*dot,
			pt[1]*costheta + c1*sintheta + w1*dot,
			pt[2]*costheta + c2*sintheta + w2*dot,
		}
	}
	// Small angle approximation: pt + rot x pt
	return [3]float64{
		pt[0] + (rot[1]*pt[2] - rot[2]*pt[1]),
		pt[1] + (rot[2]*pt[0] - rot[0]*pt[2]),
		pt[2] + (rot[0]*pt[1] - rot[1]*pt[0]),
	}
}

func rodriguesRotateT(rot, pt [3]Var) [3]Var {
	sqtheta := rot[0].Mul(rot[0]).Add(rot[1].Mul(rot[1])).Add(rot[2].Mul(rot[2]))
	if sqtheta.Val() > 1.0e-12 {
		theta := sqtheta.Sqrt()
		costheta := theta.Cos()
		sintheta := theta.Sin()
		invTheta := theta.Recip()
		w0 := rot[0].Mul(invTheta)
		w1 := rot[1].Mul(invTheta)
		w2 := rot[2].Mul(invTheta)
		c0 := w1.Mul(pt[2]).Sub(w2.Mul(pt[1]))
		c1 := w2.Mul(pt[0]).Sub(w0.Mul(pt[2]))
		c2 := w0.Mul(pt[1]).Sub(w1.Mul(pt[0]))
		dot := w0.Mul(pt[0]).Add(w1.Mul(pt[1])).Add(w2.Mul(pt[2])).Mul(costheta.SubFrom(1.0))
		return [3]Var{
			pt[0].Mul(costheta).Add(c0.Mul(sintheta)).Add(w0.Mul(dot)),
			pt[1].Mul(costheta).Add(c1.Mul(sintheta)).Add(w1.Mul(dot)),
			pt[2].Mul(costheta).Add(c2.Mul(sintheta)).Add(w2.Mul(dot)),
		}
	}
	return [3]Var{
		pt[0].Add(rot[1].Mul(pt[2]).Sub(rot[2].Mul(pt[1]))),
		pt[1].Add(rot[2].Mul(pt[0]).Sub(rot[0].Mul(pt[2]))),
		pt[2].Add(rot[0].Mul(pt[1]).Sub(rot[1].Mul(pt[0]))),
	}
}

func baObjective(params []float64, obsCam, obsPt []int, obsUV []float64, nCams, nPts int) float64 {
	offPts := nCams * 11
	offW := offPts + nPts*3
	total := 0.0
	for i := range obsCam {
		ci := obsCam[i] * 11
		pi := offPts + obsPt[i]*3
		w := params[offW+i]

		rot := [3]float64{params[ci], params[ci+1], params[ci+2]}
		translated := [3]float64{
			params[pi] - params[ci+3],
			params[pi+1] - params[ci+4],
			params[pi+2] - params[ci+5],
		}
		x := rodriguesRotate(rot, translated)
		invZ := 1.0 / x[2]
		px := x[0] * invZ
		py := x[1] * invZ
		r2 := px*px + py*py
		dist := 1.0 + params[ci+9]*r2 + params[ci+10]*r2*r2
		f := params[ci+6]
		u := f*dist*px + params[ci+7]
		v := f*dist*py + params[ci+8]

		du := w * (u - obsUV[i*2])
		dv := w * (v - obsUV[i*2+1])
		reg := 1.0 - w*w
		total += du*du + dv*dv + reg*reg
	}
	return total
}

func baObjectiveT(tp *Tape, params []Var, obsCam, obsPt []int, obsUV []float64, nCams, nPts int) Var {
	offPts := nCams * 11
	offW := offPts + nPts*3
	total := tp.Const(0.0)
	for i := range obsCam {
		ci := obsCam[i] * 11
		pi := offPts + obsPt[i]*3
		w := params[offW+i]

		rot := [3]Var{params[ci], params[ci+1], params[ci+2]}
		translated := [3]Var{
			params[pi].Sub(params[ci+3]),
			params[pi+1].Sub(params[ci+4]),
			params[pi+2].Sub(params[ci+5]),
		}
		x := rodriguesRotateT(rot, translated)
		invZ := x[2].Recip()
		px := x[0].Mul(invZ)
		py := x[1].Mul(invZ)
		r2 := px.Mul(px).Add(py.Mul(py))
		dist := params[ci+9].Mul(r2).AddC(1.0).Add(params[ci+10].Mul(r2).Mul(r2))
		f := params[ci+6]
		u := f.Mul(dist).Mul(px).Add(params[ci+7])
		v := f.Mul(dist).Mul(py).Add(params[ci+8])

		du := w.Mul(u.SubC(obsUV[i*2]))
		dv := w.Mul(v.SubC(obsUV[i*2+1]))
		reg := w.Mul(w).SubFrom(1.0)
		total = total.Add(du.Mul(du).Add(dv.Mul(dv)).Add(reg.Mul(reg)))
	}
	return total
}

// ---------------------------------------------------------------------------
// 3. LSTM (2-layer sequence model, ADBench formulation)
//    params layout per layer (8*H): weight(4*H) + bias(4*H), plus extra (3*H)
// ---------------------------------------------------------------------------

func lstmObjective(params, seq []float64, layers, hDim, seqLen int) float64 {
	layerStride := 8 * hDim
	offExtra := layers * layerStride
	hidden := make([]float64, layers*hDim)
	cell := make([]float64, layers*hDim)
	totalLoss := 0.0

	for t := 0; t < seqLen-1; t++ {
		inp := make([]float64, hDim)
		for j := 0; j < hDim; j++ {
			inp[j] = seq[t*hDim+j] * params[offExtra+j]
		}

		for l := 0; l < layers; l++ {
			base := l * layerStride
			hOff := l * hDim
			nextH := make([]float64, hDim)
			for j := 0; j < hDim; j++ {
				fg := sigmoid(inp[j]*params[base+j] + params[base+4*hDim+j])
				ig := sigmoid(hidden[hOff+j]*params[base+hDim+j] + params[base+5*hDim+j])
				og := sigmoid(inp[j]*params[base+2*hDim+j] + params[base+6*hDim+j])
				cg := math.Tanh(hidden[hOff+j]*params[base+3*hDim+j] + params[base+7*hDim+j])
				nc := cell[hOff+j]*fg + ig*cg
				nh := og * math.Tanh(nc)
				cell[hOff+j] = nc
				hidden[hOff+j] = nh
				nextH[j] = nh
			}
			inp = nextH
		}

		// Output logits -> log-softmax negative log-likelihood against next step
		logits := make([]float64, hDim)
		for j := 0; j < hDim; j++ {
			logits[j] = inp[j]*params[offExtra+hDim+j] + params[offExtra+2*hDim+j]
		}
		lse := logsumexp(logits)
		for j := 0; j < hDim; j++ {
			target := seq[(t+1)*hDim+j]
			totalLoss += target * (lse - logits[j])
		}
	}
	return totalLoss / float64((seqLen-1)*hDim)
}

func lstmObjectiveT(tp *Tape, params []Var, seq []float64, layers, hDim, seqLen int) Var {
	layerStride := 8 * hDim
	offExtra := layers * layerStride
	hidden := make([]Var, layers*hDim)
	cell := make([]Var, layers*hDim)
	for i := range hidden {
		hidden[i] = tp.Const(0.0)
		cell[i] = tp.Const(0.0)
	}
	totalLoss := tp.Const(0.0)

	for t := 0; t < seqLen-1; t++ {
		inp := make([]Var, hDim)
		for j := 0; j < hDim; j++ {
			inp[j] = params[offExtra+j].MulC(seq[t*hDim+j])
		}

		for l := 0; l < layers; l++ {
			base := l * layerStride
			hOff := l * hDim
			nextH := make([]Var, hDim)
			for j := 0; j < hDim; j++ {
				fg := sigmoidT(inp[j].Mul(params[base+j]).Add(params[base+4*hDim+j]))
				ig := sigmoidT(hidden[hOff+j].Mul(params[base+hDim+j]).Add(params[base+5*hDim+j]))
				og := sigmoidT(inp[j].Mul(params[base+2*hDim+j]).Add(params[base+6*hDim+j]))
				cg := hidden[hOff+j].Mul(params[base+3*hDim+j]).Add(params[base+7*hDim+j]).Tanh()
				nc := cell[hOff+j].Mul(fg).Add(ig.Mul(cg))
				nh := og.Mul(nc.Tanh())
				cell[hOff+j] = nc
				hidden[hOff+j] = nh
				nextH[j] = nh
			}
			inp = nextH
		}

		logits := make([]Var, hDim)
		for j := 0; j < hDim; j++ {
			logits[j] = inp[j].Mul(params[offExtra+hDim+j]).Add(params[offExtra+2*hDim+j])
		}
		lse := logsumexpT(tp, logits)
		for j := 0; j < hDim; j++ {
			target := seq[(t+1)*hDim+j]
			totalLoss = totalLoss.Add(lse.Sub(logits[j]).MulC(target))
		}
	}
	return totalLoss.DivC(float64((seqLen - 1) * hDim))
}
