//! Optical depth of a positive stock interpolated linearly in its original chart.
//! The caller supplies the path measure c σ n_H D |dt_n/ds| for that same chart.
use std::thread;
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Estimate {
    pub tau: f64,
    pub indicator: f64,
    pub evaluations: usize,
    pub subdivisions: usize,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    Grid,
    Measure,
    Budget,
    Resolution,
    Overflow,
}
#[derive(Default)]
struct Sum {
    value: f64,
    corr: f64,
}
impl Sum {
    fn add(&mut self, value: f64) {
        let x = value - self.corr;
        let next = self.value + x;
        self.corr = (next - self.value) - x;
        self.value = next;
    }
}
#[derive(Clone, Copy, Default)]
struct Panel {
    a: f64,
    b: f64,
    fa: f64,
    fm: f64,
    fb: f64,
    tol: f64,
}
pub struct History {
    knots: Vec<(f64, f64)>,
    mass: f64,
}
impl History {
    pub fn new(knots: Vec<(f64, f64)>) -> Result<Self, Error> {
        if knots.len() < 2
            || knots
                .iter()
                .any(|(s, x)| !s.is_finite() || !x.is_finite() || *x < 0.)
        {
            return Err(Error::Grid);
        }
        let mut mass = Sum::default();
        for pair in knots.windows(2) {
            let [(a, x), (b, y)] = [pair[0], pair[1]];
            if !(b > a && (b - a).is_finite()) {
                return Err(Error::Grid);
            }
            mass.add((b - a) * (0.5 * x + 0.5 * y));
        }
        if !(knots.last().unwrap().0 - knots[0].0).is_finite() {
            return Err(Error::Grid);
        }
        if !mass.value.is_finite() {
            return Err(Error::Overflow);
        }
        Ok(Self {
            knots,
            mass: mass.value,
        })
    }
    pub fn knots(&self) -> &[(f64, f64)] {
        &self.knots
    }
    /// One vectorizable contiguous scaling pass for independently declared constant weights.
    pub fn constant_batch(&self, weights: &[f64], out: &mut [f64]) -> Result<(), Error> {
        if out.len() != weights.len() || weights.iter().any(|w| !w.is_finite() || *w < 0.) {
            return Err(Error::Measure);
        }
        scale_depths(self.mass, weights, out);
        if out.iter().all(|v| v.is_finite()) {
            Ok(())
        } else {
            Err(Error::Overflow)
        }
    }
    pub fn adaptive(
        &self,
        weight: impl Fn(f64) -> f64,
        atol: f64,
        budget: usize,
    ) -> Result<Estimate, Error> {
        if !atol.is_finite() || atol <= 0. {
            return Err(Error::Measure);
        }
        let mut used = 0;
        let mut splits = 0;
        let mut total = Sum::default();
        let mut indicators = Sum::default();
        let span = self.knots.last().unwrap().0 - self.knots[0].0;
        // Recursive subdivision uses a bounded, allocation-free depth-first stack.
        let mut stack = [Panel::default(); 64];
        for pair in self.knots.windows(2) {
            let [(a, x), (b, y)] = [pair[0], pair[1]];
            let mut eval = |s: f64| -> Result<f64, Error> {
                if used == budget {
                    return Err(Error::Budget);
                }
                used += 1;
                let w = weight(s);
                if !w.is_finite() || w < 0. {
                    return Err(Error::Measure);
                }
                let t = (s - a) / (b - a);
                let v = w * ((1. - t) * x + t * y);
                if v.is_finite() {
                    Ok(v)
                } else {
                    Err(Error::Overflow)
                }
            };
            stack[0] = Panel {
                a,
                b,
                fa: eval(a)?,
                fm: eval(a.midpoint(b))?,
                fb: eval(b)?,
                tol: atol * ((b - a) / span),
            };
            let mut n = 1;
            while n > 0 {
                n -= 1;
                let p = stack[n];
                let m = p.a.midpoint(p.b);
                let l = p.a.midpoint(m);
                let r = m.midpoint(p.b);
                if !(p.a < l && l < m && m < r && r < p.b) {
                    return Err(Error::Resolution);
                }
                let fl = eval(l)?;
                let fr = eval(r)?;
                let h = p.b - p.a;
                let coarse = h * (p.fa + 4. * p.fm + p.fb) / 6.;
                let fine = h * (p.fa + 4. * fl + 2. * p.fm + 4. * fr + p.fb) / 12.;
                if !coarse.is_finite() || !fine.is_finite() {
                    return Err(Error::Overflow);
                }
                let err = (fine - coarse).abs() / 15.;
                if err <= p.tol {
                    total.add(fine);
                    indicators.add(err);
                } else {
                    if n + 2 > stack.len() {
                        return Err(Error::Resolution);
                    }
                    splits += 1;
                    stack[n] = Panel {
                        a: m,
                        b: p.b,
                        fa: p.fm,
                        fm: fr,
                        fb: p.fb,
                        tol: p.tol / 2.,
                    };
                    stack[n + 1] = Panel {
                        a: p.a,
                        b: m,
                        fa: p.fa,
                        fm: fl,
                        fb: p.fm,
                        tol: p.tol / 2.,
                    };
                    n += 2;
                }
            }
        }
        if !total.value.is_finite() || !indicators.value.is_finite() {
            return Err(Error::Overflow);
        }
        Ok(Estimate {
            tau: total.value,
            indicator: indicators.value,
            evaluations: used,
            subdivisions: splits,
        })
    }
    /// Parallelize independent rays. Cell order remains fixed within each ray.
    /// The output retains the caller's ray order, including per-ray errors.
    pub fn ray_batch<F: Fn(usize, f64) -> f64 + Sync>(
        &self,
        rays: usize,
        weight: F,
        atol: f64,
        budget: usize,
        worker_limit: usize,
    ) -> Result<(Vec<Result<Estimate, Error>>, usize), Error> {
        if worker_limit == 0 {
            return Err(Error::Budget);
        }
        let mut out = vec![Err(Error::Budget); rays];
        if rays == 0 {
            return Ok((out, 0));
        }
        let hardware = thread::available_parallelism().map_or(1, |n| n.get());
        let workers = if rays < 8 || rays.saturating_mul(self.knots.len() - 1) < 4096 {
            1
        } else {
            worker_limit.min(hardware).min(rays)
        };
        let eval = |i: usize| self.adaptive(|s| weight(i, s), atol, budget);
        if workers == 1 {
            for (i, row) in out.iter_mut().enumerate() {
                *row = eval(i)
            }
        } else {
            let chunk = rays.div_ceil(workers);
            thread::scope(|scope| {
                for (k, rows) in out.chunks_mut(chunk).enumerate() {
                    let eval = &eval;
                    scope.spawn(move || {
                        for (j, row) in rows.iter_mut().enumerate() {
                            *row = eval(k * chunk + j)
                        }
                    });
                }
            });
            return Ok((out, rays.div_ceil(chunk)));
        }
        Ok((out, 1))
    }
}
#[inline(never)]
fn scale_depths(mass: f64, weights: &[f64], out: &mut [f64]) {
    for (v, &w) in out.iter_mut().zip(weights) {
        *v = mass * w
    }
}
