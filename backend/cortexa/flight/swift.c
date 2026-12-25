/* The two sums in which a flight spends its time, once more in C (D-95): free flight under gravity (coast.py, gravity.py, sky.py)
   and the climb of many trial paths (ascent.py). The Python beside it says the same and is what is meant; tests compare both.
   Only the standard mathematics library is used. Built by tools/build_swift.sh. */

#include <math.h>
#include <string.h>

#define MOST 40 /* degrees of a gravity field */
#define TAU 6.283185307179586476925286766559

#ifndef MARK
#define MARK "unmarked"
#endif
const char *swift_mark(void) { return MARK; }

typedef struct {
  /* gravity of the middle world; degree 0: a plain ball */
  double gm, radius;
  long degree, cap;         /* cap: at most so many degrees, -1 for as many as matter */
  const double *strength;   /* degree + 1 */
  const double *terms;      /* (degree + 1) * (degree + 1) * 6: up, down, along as pairs */
  /* how it is turned, and where everything is, at even moments */
  double first, step;
  long moments;
  const double *turn;       /* moments * 9 */
  const double *between;    /* (moments - 1) * 3 */
  const double *here;       /* moments * 6, the middle world */
  long others;
  const double *there[5];
  double pulls[5];
} World;

static void where(const World *w, double t, long *i, double *u) {
  double x = (t - w->first) / w->step;
  long k = (long)x;
  if (k > w->moments - 2) k = w->moments - 2;
  if (k < 0) k = 0;
  *i = k;
  *u = x - k;
}

static void spot(const double *table, long i, double u, double step, double *out) {
  const double *a = table + 6 * i, *b = a + 6;
  double w = 1 - u, p = (1 + 2 * u) * w * w, q = u * u * (3 - 2 * u), c = step * u * w * w, d = -step * u * u * w;
  for (int k = 0; k < 3; k++) out[k] = p * a[k] + q * b[k] + c * a[k + 3] + d * b[k + 3];
}

static void turned(const World *w, long i, double s, double *m) {
  const double *b = w->between + 3 * i, *k = w->turn + 9 * i;
  double x = b[0], y = b[1], z = b[2], size = sqrt(x * x + y * y + z * z), a = size * s;
  x /= size; y /= size; z /= size;
  double c = cos(a), d = sin(a), e = 1 - c;
  double r[9] = {c + x * x * e, x * y * e - z * d, x * z * e + y * d, y * x * e + z * d, c + y * y * e, y * z * e - x * d, z * x * e - y * d, z * y * e + x * d, c + z * z * e};
  for (int p = 0; p < 3; p++) for (int q = 0; q < 3; q++) m[3 * p + q] = r[3 * p] * k[q] + r[3 * p + 1] * k[3 + q] + r[3 * p + 2] * k[6 + q];
}

static long needed(const World *w, double distance) {
  double q = w->radius / (distance > 1.0 ? distance : 1.0);
  for (long n = w->degree; n > 1; n--) if (w->strength[n] * pow(q, (double)n) > 1e-10) return n;
  return 0;
}

/* the recursion of Cunningham, as in gravity.py */
static void uneven(const World *w, const double *r, long n, double *out) {
  double x = r[0], y = r[1], z = r[2], d2 = x * x + y * y + z * z, d = sqrt(d2);
  if (n < 2) {
    double k = -w->gm / (d2 * d);
    out[0] = k * x; out[1] = k * y; out[2] = k * z;
    return;
  }
  double q = w->radius / d2, fr = x * q, fi = y * q, up = z * q, back = q * w->radius;
  double rows[3][MOST + 3][2];
  double (*one)[2] = rows[0], (*two)[2] = rows[1], (*row)[2] = rows[2];
  one[0][0] = w->radius / d; one[0][1] = 0;
  double rr = 0, ri = 0, lr = 0, li = 0, al = 0;
  long wide = w->degree + 1;
  for (long a = 1; a < n + 2; a++) {
    for (long b = 0; b < a; b++) {
      double u = (double)(2 * a - 1) / (double)(a - b) * up;
      row[b][0] = u * one[b][0]; row[b][1] = u * one[b][1];
    }
    for (long b = 0; b < a - 1; b++) {
      double v = (double)(a + b - 1) / (double)(a - b) * back;
      row[b][0] -= v * two[b][0]; row[b][1] -= v * two[b][1];
    }
    double k = (double)(2 * a - 1), gr = k * fr, gi = k * fi;
    row[a][0] = gr * one[a - 1][0] - gi * one[a - 1][1];
    row[a][1] = gr * one[a - 1][1] + gi * one[a - 1][0];
    const double *t = w->terms + (a - 1) * wide * 6;
    for (long b = 0; b < a; b++, t += 6) {
      rr += t[0] * row[b + 1][0] - t[1] * row[b + 1][1];
      ri += t[0] * row[b + 1][1] + t[1] * row[b + 1][0];
      al += t[4] * row[b][0] - t[5] * row[b][1];
      if (b) {
        lr += t[2] * row[b - 1][0] - t[3] * row[b - 1][1];
        li += t[2] * row[b - 1][1] + t[3] * row[b - 1][0];
      }
    }
    double (*old)[2] = two;
    two = one; one = row; row = old;
  }
  double g = w->gm / (w->radius * w->radius);
  out[0] = g * (lr - rr); out[1] = g * (-li - ri); out[2] = -g * al;
}

void swift_pull(const World *w, double t, const double *r, double *out) {
  long i; double u;
  where(w, t, &i, &u);
  double d = sqrt(r[0] * r[0] + r[1] * r[1] + r[2] * r[2]);
  if (w->degree) {
    double m[9], p[3], a[3];
    long n = needed(w, d);
    if (w->cap >= 0 && w->cap < n) n = w->cap;
    turned(w, i, u, m);
    for (int k = 0; k < 3; k++) p[k] = m[3 * k] * r[0] + m[3 * k + 1] * r[1] + m[3 * k + 2] * r[2];
    uneven(w, p, n, a);
    for (int k = 0; k < 3; k++) out[k] = m[k] * a[0] + m[3 + k] * a[1] + m[6 + k] * a[2];
  } else {
    double k = -w->gm / (d * d * d);
    out[0] = k * r[0]; out[1] = k * r[1]; out[2] = k * r[2];
  }
  double h[3], s[3];
  spot(w->here, i, u, w->step, h);
  for (long o = 0; o < w->others; o++) {
    spot(w->there[o], i, u, w->step, s);
    double sx = s[0] - h[0], sy = s[1] - h[1], sz = s[2] - h[2], dx = sx - r[0], dy = sy - r[1], dz = sz - r[2];
    double a2 = dx * dx + dy * dy + dz * dz, b2 = sx * sx + sy * sy + sz * sz;
    double p = w->pulls[o] / (a2 * sqrt(a2)), q = w->pulls[o] / (b2 * sqrt(b2));
    out[0] += dx * p - sx * q; out[1] += dy * p - sy * q; out[2] += dz * p - sz * q;
  }
}

static void slope(const World *w, double t, const double *y, double *f) {
  f[0] = y[3]; f[1] = y[4]; f[2] = y[5];
  swift_pull(w, t, y, f + 3);
}

/* The numbers of Dormand and Prince come from SciPy, so that there is one source of them. */
typedef struct { const double *A, *B, *C, *E3, *E5, *D; } Tableau; /* A: 16 x 16, C: 16, D: 4 x 16 */

/* One accepted step, as scipy.integrate.DOP853 takes it. io: t, h_abs, h of the step. Returns 0 if the step became too small. */
int swift_step(const World *w, const Tableau *q, double *io, double *y, double *f, double *old, double *K, double way, double bound, double most, double rtol, const double *atol) {
  double t = io[0], h_abs = io[1], least = 10 * fabs(nextafter(t, way * INFINITY) - t);
  if (h_abs > most) h_abs = most; else if (h_abs < least) h_abs = least;
  int refused = 0;
  for (;;) {
    if (h_abs < least) return 0;
    double h = h_abs * way, next = t + h, x[6], fresh[6];
    if (way * (next - bound) > 0) next = bound;
    h = next - t; h_abs = fabs(h);
    memcpy(K, f, 6 * sizeof(double));
    for (int s = 1; s < 12; s++) {
      for (int k = 0; k < 6; k++) {
        double sum = 0;
        for (int j = 0; j < s; j++) sum += K[6 * j + k] * q->A[16 * s + j];
        x[k] = y[k] + sum * h;
      }
      slope(w, t + q->C[s] * h, x, K + 6 * s);
    }
    double e5 = 0, e3 = 0;
    for (int k = 0; k < 6; k++) {
      double sum = 0;
      for (int j = 0; j < 12; j++) sum += K[6 * j + k] * q->B[j];
      fresh[k] = y[k] + h * sum;
    }
    slope(w, t + h, fresh, K + 72);
    for (int k = 0; k < 6; k++) {
      double a = fabs(y[k]), b = fabs(fresh[k]), scale = atol[k] + (a > b ? a : b) * rtol, s5 = 0, s3 = 0;
      for (int j = 0; j < 13; j++) { s5 += K[6 * j + k] * q->E5[j]; s3 += K[6 * j + k] * q->E3[j]; }
      s5 /= scale; s3 /= scale;
      e5 += s5 * s5; e3 += s3 * s3;
    }
    double error = e5 == 0 && e3 == 0 ? 0 : fabs(h) * e5 / sqrt((e5 + 0.01 * e3) * 6);
    if (error < 1) {
      double factor = error == 0 ? 10 : 0.9 * pow(error, -1.0 / 8);
      if (factor > 10) factor = 10;
      if (refused && factor > 1) factor = 1;
      memcpy(old, y, 6 * sizeof(double));
      memcpy(y, fresh, 6 * sizeof(double));
      memcpy(f, K + 72, 6 * sizeof(double));
      io[0] = next; io[1] = h_abs * factor; io[2] = h;
      return 1;
    }
    double factor = 0.9 * pow(error, -1.0 / 8);
    h_abs *= factor > 0.2 ? factor : 0.2;
    refused = 1;
    if (!(h_abs == h_abs)) return 0;
  }
}

/* The curve between two steps: F is 7 x 6. */
void swift_curve(const World *w, const Tableau *q, double from, double h, const double *y, const double *f, const double *old, double *K, double *F) {
  double x[6];
  for (int s = 13; s < 16; s++) {
    for (int k = 0; k < 6; k++) {
      double sum = 0;
      for (int j = 0; j < s; j++) sum += K[6 * j + k] * q->A[16 * s + j];
      x[k] = old[k] + sum * h;
    }
    slope(w, from + q->C[s] * h, x, K + 6 * s);
  }
  for (int k = 0; k < 6; k++) {
    double d = y[k] - old[k];
    F[k] = d; F[6 + k] = h * K[k] - d; F[12 + k] = 2 * d - h * (f[k] + K[k]);
    for (int i = 0; i < 4; i++) {
      double sum = 0;
      for (int j = 0; j < 16; j++) sum += q->D[16 * i + j] * K[6 * j + k];
      F[18 + 6 * i + k] = h * sum;
    }
  }
}

/* -- the climb (ascent.py: Problem.run) ------------------------------------------------------------------------------------ */

typedef struct {
  double gm, j2, re, omega, a_e, flat, frontal;
  double up0[3], east[3], north[3], start_r[3], start_v[3];
  double steer, span, rise, leaning, blend, last_light, zero, r_goal, apoapsis; /* apoapsis: < 0 for none */
  long air_last; double air_top, air_step;                                     /* air_last 0: no air */
  const double *rho, *press, *sound;
  long moments; const double *at, *mass, *thrust, *area;
  long pieces; const double *starts, *ends;
  long has_air;
} Rise;

static const double MACH[9] = {0, 0.6, 0.85, 1.05, 1.3, 2.0, 3.0, 5.0, 10.0}, DRAG[9] = {0.28, 0.28, 0.38, 0.56, 0.52, 0.40, 0.30, 0.24, 0.22};

/* as numpy.interp */
static long seat(const double *x, long n, double v, long *hint) {
  long i = *hint;
  if (i < n - 1 && x[i] <= v && v < x[i + 1]) return i;
  long lo = 0, hi = n - 1;
  while (hi - lo > 1) { long m = (lo + hi) / 2; if (x[m] <= v) lo = m; else hi = m; }
  return *hint = lo;
}
static double between_(const double *x, const double *y, long n, double v, long i) {
  if (v <= x[0]) return y[0];
  if (v >= x[n - 1]) return y[n - 1];
  return (y[i + 1] - y[i]) / (x[i + 1] - x[i]) * (v - x[i]) + y[i];
}

static double dot3(const double *a, const double *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
static void unit3(double *a) { double n = sqrt(dot3(a, a) + 1e-12); a[0] /= n; a[1] /= n; a[2] /= n; }

/* `first` is the moment of the first path of the bundle: the blends go by it, as in Python. */
static void rate(const Rise *p, double t, double first, const double *r, const double *v, const double *x, double m, double thrust, double area, double middle, double *out) {
  double d2 = dot3(r, r), d = sqrt(d2), up[3] = {r[0] / d, r[1] / d, r[2] / d}, z2 = up[2] * up[2];
  double k = 1.5 * p->j2 * p->re * p->re / d2, g0 = -p->gm / d2, fp = g0 * (1 - k * (5 * z2 - 1));
  double g[3] = {fp * up[0], fp * up[1], g0 * (1 - k * (5 * z2 - 3)) * up[2]};
  double w[3] = {v[0] + p->omega * r[1], v[1] - p->omega * r[0], v[2]};
  double push = thrust, drag = 0;
  if (p->air_last) {
    double h = d - p->a_e * (1 - p->flat * z2 * (1 + 1.5 * p->flat * (1 - z2)));
    if (h < p->air_top) {
      double w2 = dot3(w, w) + 1e-12, speed = sqrt(w2), a = (h + 1000.0) / p->air_step, c = a < 0 ? 0 : a;
      if (c > p->air_last) c = p->air_last;
      long i = (long)c;
      double s = a - i;
      if (s < 0) s = 0; else if (s > 1) s = 1;
      double rho = p->rho[i] + s * (p->rho[i + 1] - p->rho[i]), press = p->press[i] + s * (p->press[i + 1] - p->press[i]), sound = p->sound[i] + s * (p->sound[i + 1] - p->sound[i]);
      double mach = speed / sound;
      long hint = 0;
      double cd = mach >= 10 ? DRAG[8] : between_(MACH, DRAG, 9, mach, seat(MACH, 9, mach, &hint));
      drag = -0.5 * rho * w2 * cd * p->frontal / m / speed;
      push = thrust - press * area;
      if (push < 0) push = 0;
    }
  }
  double tilt[3] = {0, 0, 0}, ahead[3];
  double sa = sin(x[1]), ca = cos(x[1]);
  for (int i = 0; i < 3; i++) ahead[i] = sa * p->east[i] + ca * p->north[i];
  int guided = middle > p->steer;
  if (guided) {
    double a = dot3(ahead, up), flat[3];
    for (int i = 0; i < 3; i++) flat[i] = ahead[i] - a * up[i];
    double f2 = dot3(flat, flat), s = (t - p->steer) / p->span, tan_ = x[2] + s * (x[3] + s * x[4]), c = 1 / sqrt(1 + tan_ * tan_), n = c / sqrt(f2);
    for (int i = 0; i < 3; i++) tilt[i] = n * flat[i] + c * tan_ * up[i];
  }
  if (middle < p->steer + p->blend) {
    double old[3];
    if (middle < p->rise) memcpy(old, p->up0, sizeof old);
    else {
      double side[3] = {ahead[1] * up[2] - ahead[2] * up[1], ahead[2] * up[0] - ahead[0] * up[2], ahead[0] * up[1] - ahead[1] * up[0]};
      double n = sqrt(dot3(side, side));
      for (int i = 0; i < 3; i++) side[i] /= n;
      double a = dot3(w, side);
      for (int i = 0; i < 3; i++) old[i] = w[i] - a * side[i];
      unit3(old);
      if (middle < p->rise + p->leaning) {
        double q = sin(TAU / 2 * (first - p->rise) / p->leaning), b = x[0] * (TAU / 360) * (q * q), e = dot3(ahead, old), aside[3];
        for (int i = 0; i < 3; i++) aside[i] = ahead[i] - e * old[i];
        unit3(aside);
        for (int i = 0; i < 3; i++) old[i] = cos(b) * old[i] + sin(b) * aside[i];
      }
    }
    if (guided) {
      double b = (first - p->steer) / p->blend;
      if (b < 0) b = 0; else if (b > 1) b = 1;
      for (int i = 0; i < 3; i++) tilt[i] = b * tilt[i] + (1 - b) * old[i];
      unit3(tilt);
    } else memcpy(tilt, old, sizeof tilt);
  }
  double a = push / m;
  for (int i = 0; i < 3; i++) out[i] = g[i] + drag * w[i] + a * tilt[i];
}

/* xs: 8 x n as in Python. out: r 3n, v 3n, t n, low n, found n, at 3n, one after the other. */
void swift_climb(const Rise *p, long n, const double *xs, double fine, long watch, const double *stop, double *out) {
  double *R = out, *V = out + 3 * n, *T = out + 6 * n, *low = out + 7 * n, *found = out + 8 * n, *at = out + 9 * n;
  for (long j = 0; j < n; j++) {
    for (int i = 0; i < 3; i++) { R[i * n + j] = p->start_r[i]; V[i * n + j] = p->start_v[i]; at[i * n + j] = NAN; }
    T[j] = 0; low[j] = INFINITY; found[j] = NAN;
  }
  for (long c = 0; c < p->pieces; c++) {
    double start = p->starts[c], end = p->ends[c], most = -INFINITY;
    int any = 0;
    for (long j = 0; j < n; j++) {
      double a = fmin(start, stop[j]), b = fmin(end, stop[j]);
      any |= b > a;
      if (b > most) most = b;
    }
    if (!any) break;
    double size = (p->has_air ? (start < 170 ? 2.0 : 8.0) : 5.0) * fine;
    long k = (long)ceil((most - start) / size - 1e-9);
    if (k < 1) k = 1;
    double mid = (start + end) / 2, a0 = fmin(start, stop[0]), d0 = (fmin(end, stop[0]) - a0) / k;
    for (long j = 0; j < n; j++) {
      double a = fmin(start, stop[j]), b = fmin(end, stop[j]), dt = (b - a) / k, h2 = dt / 2, r[3], v[3], x[8];
      long hint = 0;
      for (int i = 0; i < 3; i++) { r[i] = R[i * n + j]; v[i] = V[i * n + j]; }
      for (int i = 0; i < 8; i++) x[i] = xs[i * n + j];
      for (long s = 0; s < k; s++) {
        double now = a + s * dt, first = a0 + s * d0, when[3] = {now, now + h2, now + dt}, m[3], f[3], e[3];
        for (int i = 0; i < 3; i++) {
          double tt = fmin(fmax(when[i], start + 1e-6), end - 1e-6);
          long o = seat(p->at, p->moments, tt, &hint);
          m[i] = between_(p->at, p->mass, p->moments, tt, o); f[i] = between_(p->at, p->thrust, p->moments, tt, o); e[i] = between_(p->at, p->area, p->moments, tt, o);
        }
        double k1[3], k2[3], k3[3], k4[3], v2[3], v3[3], v4[3], q[3];
        rate(p, now, first, r, v, x, m[0], f[0], e[0], mid, k1);
        for (int i = 0; i < 3; i++) { v2[i] = v[i] + h2 * k1[i]; q[i] = r[i] + h2 * v[i]; }
        rate(p, now + h2, first + d0 / 2, q, v2, x, m[1], f[1], e[1], mid, k2);
        for (int i = 0; i < 3; i++) { v3[i] = v[i] + h2 * k2[i]; q[i] = r[i] + h2 * v2[i]; }
        rate(p, now + h2, first + d0 / 2, q, v3, x, m[1], f[1], e[1], mid, k3);
        for (int i = 0; i < 3; i++) { v4[i] = v[i] + dt * k3[i]; q[i] = r[i] + dt * v3[i]; }
        rate(p, now + dt, first + d0, q, v4, x, m[2], f[2], e[2], mid, k4);
        for (int i = 0; i < 3; i++) {
          r[i] += dt / 6 * (v[i] + 2 * v2[i] + 2 * v3[i] + v4[i]);
          v[i] += dt / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]);
        }
        double d = sqrt(dot3(r, r));
        if (d < low[j] || d != d) low[j] = d;
        if (watch && start >= p->last_light - 1e-6 && found[j] != found[j]) {
          double energy = dot3(v, v) / 2 - p->gm / d, far = p->apoapsis >= 0 ? p->zero + p->apoapsis : p->r_goal;
          if (energy >= -p->gm / (p->zero + x[7] + far)) {
            found[j] = now + dt;
            at[j] = d; at[n + j] = dot3(v, r) / d; at[2 * n + j] = sqrt(dot3(v, v));
          }
        }
      }
      for (int i = 0; i < 3; i++) { R[i * n + j] = r[i]; V[i * n + j] = v[i]; }
      T[j] = b;
    }
  }
}
