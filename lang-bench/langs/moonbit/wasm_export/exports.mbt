#export_name("bench_sieve")
pub fn bench_sieve(n : Int) -> UInt64 { @langbench.bench_sieve(n) }

#export_name("bench_matmul")
pub fn bench_matmul(n : Int) -> UInt64 { @langbench.bench_matmul(n) }

#export_name("bench_quicksort")
pub fn bench_quicksort(n : Int) -> UInt64 { @langbench.bench_quicksort(n) }

#export_name("bench_nqueens")
pub fn bench_nqueens(n : Int) -> UInt64 { @langbench.bench_nqueens(n) }

#export_name("bench_chacha20")
pub fn bench_chacha20(n : Int) -> UInt64 { @langbench.bench_chacha20(n) }
