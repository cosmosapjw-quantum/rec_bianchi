//! Frozen, homogeneous H I absorption subproblem in the normal tetrad.
//! The spectral and directional propagators share physical opacity and initial data.
use super::*;
use crate::frame::MaterialVelocity;
use crate::rec_integrated::{
    atom::Atom,
    material::{FIT, verner},
};

/// Per interface: effective alpha [m^3/s] and mean incident kinetic energy [eV].
/// The total signed return energy across both interfaces [eV m^3/s] is repeated
/// in each row. Canonical values are absent at T_m/T_r>1; overlap queries outside
/// its tabulated radiation-temperature range return a domain error.
pub struct CaptureComparison {
    pub ratio: f64,
    pub interface: usize,
    pub alpha: f64,
    pub mean_ev: f64,
    pub return_ev_m3_s: f64,
    pub canonical: Option<(f64, f64)>,
}

pub fn compare_capture(
    shells: usize,
    order: usize,
    tr_kelvin: f64,
    ratios: &[f64],
) -> Result<Vec<CaptureComparison>> {
    if ![64, 128, 192].contains(&order) || !tr_kelvin.is_finite() || tr_kelvin <= 0. {
        return Err("unsupported atomic quadrature or bath temperature".into());
    }
    let atom = Atom::new(shells)?;
    let inputs = Inputs::load();
    let mut rows = Vec::new();
    for &ratio in ratios {
        let tm = tr_kelvin * ratio;
        let finite = atom.rates(tm, tr_kelvin, order)?;
        let classical = if ratio <= 1. {
            Some(inputs.rate(KBN * tr_kelvin, ratio)?)
        } else {
            None
        };
        for i in 0..2 {
            rows.push(CaptureComparison {
                ratio,
                interface: i,
                alpha: finite.alpha[i],
                mean_ev: finite.k[i] / finite.alpha[i],
                return_ev_m3_s: finite.ret,
                canonical: classical
                    .map(|x| (x.a[i] * 1e-6, KBN * tm * (1.5 + ratio * x.d[i] / x.a[i]))),
            });
        }
    }
    Ok(rows)
}

fn basis(mu: f64, n: usize) -> Vec<f64> {
    let mut p = vec![1.; n];
    if n > 1 {
        p[1] = mu;
    }
    for l in 2..n {
        p[l] = ((2 * l - 1) as f64 * mu * p[l - 1] - (l - 1) as f64 * p[l - 2]) / l as f64;
    }
    for (l, x) in p.iter_mut().enumerate() {
        *x *= ((2 * l + 1) as f64).sqrt();
    }
    p
}

/// Taylor action; for scaled row-sum norm c<=1 the tail beyond term k
/// has infinity norm <= ||term_k|| c/(k+1) / (1-c/(k+2)).
fn decay(matrix: &[f64], initial: &[f64]) -> Result<Vec<f64>> {
    let n = initial.len();
    if matrix.iter().any(|v| !v.is_finite()) {
        return Err("non-finite angular attenuation matrix".into());
    }
    let norm = matrix
        .chunks_exact(n)
        .map(|row| sum(row.iter().map(|v| v.abs())))
        .fold(0_f64, f64::max);
    if !norm.is_finite() || norm > 4096. {
        return Err("matrix exponential scaling exceeds bounded cell".into());
    }
    let steps = (norm.ceil() as usize).max(1);
    let c = norm / steps as f64;
    let mut state = initial.to_vec();
    for _ in 0..steps {
        let mut term = state.clone();
        let mut value = state.clone();
        let mut converged = false;
        for k in 1..=64 {
            let scale = -1. / (steps as f64 * k as f64);
            term = matrix
                .chunks_exact(n)
                .map(|row| scale * dot(row, &term))
                .collect();
            for (v, t) in value.iter_mut().zip(&term) {
                *v += t;
            }
            let tail = term.iter().map(|x| x.abs()).fold(0_f64, f64::max) * c
                / (k + 1) as f64
                / (1. - c / (k + 2) as f64);
            // In exact arithmetic the true PSD step contracts in L2. Bounding
            // the local infinity-norm tail by tol/(steps*sqrt(n)) then bounds
            // the accumulated L2 truncation error by tol, excluding roundoff.
            if tail <= 2e-15 / (steps as f64 * (n as f64).sqrt()) {
                converged = true;
                break;
            }
        }
        if !converged {
            return Err("matrix action tail unresolved".into());
        }
        state = value;
    }
    Ok(state)
}

pub struct AngularComparison {
    pub directional: Vec<f64>,
    pub hierarchy: Vec<f64>,
}

/// f(0,mu)=1+p4*P4. Both outputs are projections in sqrt(2l+1) P_l.
/// At L<4 the hierarchy starts with the orthogonal projection of the same sky.
pub fn compare_absorption(
    beta: f64,
    energy_ev: f64,
    column_m2: f64,
    p4: f64,
    lmax: usize,
    order: usize,
) -> Result<AngularComparison> {
    if !(0..=48).contains(&lmax)
        || !(8..=256).contains(&order)
        || order <= lmax
        || !column_m2.is_finite()
        || column_m2 < 0.
        || !energy_ev.is_finite()
        || energy_ev <= 0.
        || !p4.is_finite()
        || p4.abs() > 1.
    {
        return Err("angular cell domain".into());
    }
    let velocity = MaterialVelocity::new([0., 0., beta]).map_err(|e| format!("{e:?}"))?;
    let gamma = velocity.gamma();
    if gamma * (1. + beta.abs()) * energy_ev > 50000. {
        return Err("Verner energy bound".into());
    }
    // The sign of E' - chi equals the sign of E - chi/gamma - E*beta*mu.
    // Rationalize 1-1/gamma to resolve an exactly-threshold ray at tiny tilt.
    let threshold_offset =
        (energy_ev - FIT[0]) + FIT[0] * beta * beta / (1. + velocity.inverse_gamma());
    let mut edges = vec![-1., 1.];
    if beta != 0. {
        let split = (threshold_offset / energy_ev) / beta;
        if (-1.0..1.).contains(&split) && split > -1. {
            edges.insert(1, split);
        }
    }
    let n = lmax + 1;
    let nodes = gauss(order);
    let mut m = vec![0.; n * n];
    let mut rays = vec![0.; n];
    for segment in edges.windows(2) {
        let half = (segment[1] - segment[0]) / 2.;
        let mid = (segment[1] + segment[0]) / 2.;
        for &(z, w) in &nodes {
            let mu = mid + half * z;
            let p = basis(mu, n.max(5));
            let weight = half * w / 2.;
            let ray = velocity
                .normal_to_material_ray(energy_ev, [(1. - mu * mu).sqrt(), 0., mu])
                .map_err(|e| format!("{e:?}"))?;
            let above_threshold = (-beta * mu).mul_add(energy_ev, threshold_offset) >= 0.;
            let sigma = if above_threshold {
                verner(0, ray.energy_material_ev().max(FIT[0]))?
            } else {
                0.
            };
            let depth = column_m2 * (ray.doppler() * sigma);
            if !depth.is_finite() {
                return Err("non-finite angular optical depth".into());
            }
            let full = weight * (1. + p4 * p[4] / 3.) * (-depth).exp();
            for i in 0..n {
                rays[i] += full * p[i];
                for j in 0..n {
                    m[i * n + j] += weight * depth * p[i] * p[j];
                }
            }
        }
    }
    let mut initial = vec![0.; n];
    initial[0] = 1.;
    if lmax >= 4 {
        initial[4] = p4 / 3.;
    }
    Ok(AngularComparison {
        directional: rays,
        hierarchy: decay(&m, &initial)?,
    })
}

/// Direct quadrature versus the actual two-sided finite grid at the solver bath.
/// Columns: ratio, channel, relative alpha, relative mean-energy, total signed
/// return heat discrepancy in eV m^3/s. Return is shared across channels.
pub fn compare_interpolation(shells: usize, tr_kelvin: f64) -> Result<Vec<[f64; 5]>> {
    let mut inputs = Inputs::load();
    inputs.finite = Some(super::atom::FiniteGrid::new(shells)?);
    let direct = Atom::new(shells)?;
    let mut rows = Vec::new();
    for ratio in [0.99999, 1., 1.00001] {
        let dm = direct.rates(tr_kelvin * ratio, tr_kelvin, 128)?;
        let mesh = inputs.rate(KBN * tr_kelvin, ratio)?;
        for j in 0..2 {
            let mean = KB * tr_kelvin * ratio * (1.5 + ratio * mesh.d[j] / mesh.a[j]);
            rows.push([
                ratio,
                j as f64,
                mesh.a[j] * 1e-6 / dm.alpha[j] - 1.,
                mean / (dm.k[j] / dm.alpha[j]) - 1.,
                mesh.ret * 1e-6 - dm.ret,
            ]);
        }
    }
    Ok(rows)
}
