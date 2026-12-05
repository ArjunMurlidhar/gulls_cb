#ifndef FSPL_GATE_H
#define FSPL_GATE_H

#include <cmath>

// Whether fit_current_series should run a finite-source fit.
// u0 is the source impact parameter of the series being fit (Event->u0):
// the catalog impact parameter, or, for a dual circumbinary curve, cb_u0
// or the effective-host impact parameter the caller installed.
// rs is the catalog source radius (Event->rs).
// chisq is the point-source chi-square; min_chisq is MIN_CHISQUARED.
// Event->umin is a sampled separation, not this impact parameter.
inline bool fspl_fit_warranted(double u0, double rs, double chisq, double min_chisq)
{
  return std::abs(u0) < 10.0 * rs && chisq > min_chisq;
}

#endif
