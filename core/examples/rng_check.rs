//! Direct test of the random sources (JCGM 101 Annex C): mean, variance and tail probabilities of the
//! uniform and the Gaussian generator over many independent streams.
//!
//!     cargo run --release -p uncertainty-core --example rng_check -- [streams] [draws per stream] [first stream]
use uncertainty_core::rng::Rng;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let streams: u64 = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(64);
    let draws: u64 = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(50_000_000);
    let first: u64 = args.get(3).and_then(|s| s.parse().ok()).unwrap_or(0);
    let threads = std::thread::available_parallelism().map(|n| n.get() as u64).unwrap_or(1);
    let z = 1.959_963_984_540_054_f64;
    let mut handles = Vec::new();
    for t in 0..threads {
        handles.push(std::thread::spawn(move || {
            // sums: n, Σz, Σz², count(z > 1.96), count(z < −1.96), Σu, count(u < 0.025), count(u > 0.975),
            //       Σ(cos-branch), Σ(sin-branch)
            let mut acc = [0f64; 12];
            let mut s = t;
            while s < streams {
                let mut rng = Rng::new(5000 + first + s);
                let (mut sz, mut szz, mut hi, mut lo) = (0f64, 0f64, 0u64, 0u64);
                let (mut sc, mut ss) = (0f64, 0f64);
                let (mut se, mut big) = (0f64, 0u64);
                for i in 0..draws {
                    let v = rng.normal();
                    sz += v;
                    szz += v * v;
                    hi += (v > z) as u64;
                    lo += (v < -z) as u64;
                    se += (0.5 * v).exp();
                    big += (v.abs() > 4.0) as u64;
                    if i % 2 == 0 {
                        sc += v;
                    } else {
                        ss += v;
                    }
                }
                let mut rng = Rng::new(900_000 + first + s);
                let (mut su, mut ulo, mut uhi) = (0f64, 0u64, 0u64);
                for _ in 0..draws {
                    let u = rng.uniform();
                    su += u;
                    ulo += (u < 0.025) as u64;
                    uhi += (u > 0.975) as u64;
                }
                acc[0] += draws as f64;
                acc[1] += sz;
                acc[2] += szz;
                acc[3] += hi as f64;
                acc[4] += lo as f64;
                acc[5] += su;
                acc[6] += ulo as f64;
                acc[7] += uhi as f64;
                acc[8] += sc;
                acc[9] += ss;
                acc[10] += se;
                acc[11] += big as f64;
                s += threads;
            }
            acc
        }));
    }
    let mut a = [0f64; 12];
    for h in handles {
        let r = h.join().unwrap();
        for (x, y) in a.iter_mut().zip(r) {
            *x += y;
        }
    }
    let n = a[0];
    let se_p = (0.025 * 0.975 / n).sqrt();
    println!("draws {n:.3e} (per generator)");
    println!("normal  mean      {:+.3e}  (se {:.1e}, z = {:+.2})", a[1] / n, 1.0 / n.sqrt(), a[1] / n * n.sqrt());
    println!(
        "        cos part  {:+.3e}  sin part {:+.3e}  (se {:.1e} each)",
        2.0 * a[8] / n,
        2.0 * a[9] / n,
        (2.0 / n).sqrt()
    );
    println!(
        "normal  variance  {:.7}  (se {:.1e}, z = {:+.2})",
        a[2] / n,
        (2.0 / n).sqrt(),
        (a[2] / n - 1.0) / (2.0 / n).sqrt()
    );
    println!("normal  P(Z > 1.96)  {:.7}  (z = {:+.2})", a[3] / n, (a[3] / n - 0.025) / se_p);
    println!("normal  P(Z < -1.96) {:.7}  (z = {:+.2})", a[4] / n, (a[4] / n - 0.025) / se_p);
    let (m_exp, sd_exp) = (0.125f64.exp(), ((0.25f64.exp() - 1.0) * 0.25f64.exp()).sqrt());
    println!(
        "normal  E exp(Z/2)   {:.7}  (exact {:.7}, z = {:+.2})",
        a[10] / n,
        m_exp,
        (a[10] / n - m_exp) / (sd_exp / n.sqrt())
    );
    let p4 = 6.334_248_366_623_985e-5;
    println!(
        "normal  P(|Z| > 4)   {:.4e}  (exact {:.4e}, z = {:+.2})",
        a[11] / n,
        p4,
        (a[11] / n - p4) / (p4 / n).sqrt()
    );
    println!("uniform mean      {:.8}  (z = {:+.2})", a[5] / n, (a[5] / n - 0.5) / (1.0 / (12.0 * n)).sqrt());
    println!("uniform P(U < 0.025) {:.7}  (z = {:+.2})", a[6] / n, (a[6] / n - 0.025) / se_p);
    println!("uniform P(U > 0.975) {:.7}  (z = {:+.2})", a[7] / n, (a[7] / n - 0.025) / se_p);
}
