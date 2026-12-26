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
  long blows; const double *wind_e, *wind_n; double lift; /* the wind on the grid of the air; blows 0: still air */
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
  double push = thrust, drag = 0, bend = 0, h = d - p->a_e * (1 - p->flat * z2 * (1 + 1.5 * p->flat * (1 - z2)));
  double still[3] = {w[0], w[1], w[2]}, pressed = 0;
  if (p->blows) {
    double a = (h + 1000.0) / 100.0;
    if (a < 0) a = 0;
    if (a > p->blows - 1.001) a = p->blows - 1.001;
    long i = (long)a;
    double s = a - i, we = p->wind_e[i] + s * (p->wind_e[i + 1] - p->wind_e[i]), wn = p->wind_n[i] + s * (p->wind_n[i + 1] - p->wind_n[i]);
    double level = sqrt(up[0] * up[0] + up[1] * up[1]), ex = -up[1] / level, ey = up[0] / level;
    w[0] -= we * ex - wn * up[2] * ey;
    w[1] -= we * ey + wn * up[2] * ex;
    w[2] -= wn * level;
  }
  if (p->air_last) {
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
      pressed = 0.5 * rho * w2;
      if (p->blows) bend = 0.5 * rho * w2 * p->frontal * p->lift / m;
      push = thrust - press * area;
      if (push < 0) push = 0;
    }
  }
  double tilt[3] = {0, 0, 0}, ahead[3];
  double sa = sin(x[1]), ca = cos(x[1]);
  for (int i = 0; i < 3; i++) ahead[i] = sa * p->east[i] + ca * p->north[i];
  int guided = middle > p->steer;
  if (guided) {
    double st = sin(x[1] + x[8]), ct = cos(x[1] + x[8]), later[3], flat[3];
    for (int i = 0; i < 3; i++) later[i] = st * p->east[i] + ct * p->north[i];
    double a = dot3(later, up);
    for (int i = 0; i < 3; i++) flat[i] = later[i] - a * up[i];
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
      double a = dot3(still, side);
      for (int i = 0; i < 3; i++) old[i] = still[i] - a * side[i];
      unit3(old);
      if (middle < p->rise + p->leaning) {
        double q = sin(TAU / 2 * (first - p->rise) / p->leaning), b = x[0] * (TAU / 360) * (q * q), e = dot3(ahead, old), aside[3];
        for (int i = 0; i < 3; i++) aside[i] = ahead[i] - e * old[i];
        unit3(aside);
        for (int i = 0; i < 3; i++) old[i] = cos(b) * old[i] + sin(b) * aside[i];
      }
      if (p->blows) {
        double u = (pressed - 3e3) / 9e3, ramp = (first - p->rise) / p->blend, speed = sqrt(dot3(w, w) + 1e-12);
        u = u < 0 ? 0 : u > 1 ? 1 : u;
        ramp = ramp < 0 ? 0 : ramp > 1 ? 1 : ramp;
        u = u * u * (3 - 2 * u);
        double off = x[5] * (TAU / 360) * ramp;
        for (int i = 0; i < 3; i++) old[i] = (1 - u) * (old[i] + off * side[i]) + u * w[i] / speed;
        unit3(old);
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
  if (bend > 0) {
    double flow[3] = {w[0], w[1], w[2]};
    double speed = sqrt(dot3(w, w) + 1e-12);
    for (int i = 0; i < 3; i++) flow[i] /= speed;
    double e = dot3(tilt, flow);
    for (int i = 0; i < 3; i++) out[i] += bend * (tilt[i] - e * flow[i]);
  }
}

/* xs: 9 x n as in Python. out: r 3n, v 3n, t n, low n, found n, at 3n, one after the other. */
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
      double a = fmin(start, stop[j]), b = fmin(end, stop[j]), dt = (b - a) / k, h2 = dt / 2, r[3], v[3], x[9];
      long hint = 0;
      for (int i = 0; i < 3; i++) { r[i] = R[i * n + j]; v[i] = V[i * n + j]; }
      for (int i = 0; i < 9; i++) x[i] = xs[i * n + j];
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

/* -- the way back of a stage (recover.py: Fall) ------------------------------------------------------------------------------ */

typedef struct {
  double gm, j2, re, spin, a, b, area, one, loss, flow, ground, dry, slow, hard;
  long layers; /* 0: no air */
  const double *z, *log_, *temp;
  double gas, gamma, fade;
  long first, land;
  double share;
  long blows; const double *wind_e, *wind_n; /* as for the climb */
} Down;

static const double PULL_M[7] = {0, 0.7, 1.0, 1.5, 2.5, 5.0, 10.0}, PULL_C[7] = {0.9, 0.95, 1.35, 1.5, 1.4, 1.3, 1.25};
static double curve7(double x) {
  if (x <= PULL_M[0]) return PULL_C[0];
  for (int i = 0; i < 6; i++) if (x <= PULL_M[i + 1]) return PULL_C[i] + (PULL_C[i + 1] - PULL_C[i]) * (x - PULL_M[i]) / (PULL_M[i + 1] - PULL_M[i]);
  return PULL_C[6];
}

static double level(const Down *f, const double *y, double *d) {
  *d = sqrt(y[0] * y[0] + y[1] * y[1] + y[2] * y[2]);
  double s = y[2] / *d;
  return *d - f->a * f->b / sqrt(f->b * f->b + (f->a * f->a - f->b * f->b) * s * s);
}

static void air_at(const Down *f, double z, double *rho, double *sound) {
  long n = f->layers, i;
  double g, h, extra = 0;
  if (z > f->z[n - 1]) { i = n - 2; h = 1; extra = f->fade * (z - f->z[n - 1]); }
  else {
    long lo = 0, hi = n; /* as bisect_left */
    while (lo < hi) { long m = (lo + hi) / 2; if (f->z[m] < z) lo = m + 1; else hi = m; }
    i = lo - 1; if (i < 0) i = 0; if (i > n - 2) i = n - 2;
    h = (z - f->z[i]) / (f->z[i + 1] - f->z[i]);
    if (h < -1) h = -1; else if (h > 1) h = 1;
  }
  g = 1 - h;
  double t = g * f->temp[i] + h * f->temp[i + 1];
  *rho = exp(g * f->log_[i] + h * f->log_[i + 1] + extra);
  *sound = sqrt(f->gamma * f->gas * t);
}

static void fall_rate(const Down *f, const double *y, long n, double share, const double *aim, double *out, double *press, double *load) {
  double d, h = level(f, y, &d), s2 = (y[2] / d) * (y[2] / d), g = -f->gm / (d * d * d), k = 1.5 * f->j2 * (f->re / d) * (f->re / d), w = f->spin;
  double ax = g * y[0] * (1 - k * (5 * s2 - 1)) + 2 * w * y[4] + w * w * y[0], ay = g * y[1] * (1 - k * (5 * s2 - 1)) - 2 * w * y[3] + w * w * y[1], az = g * y[2] * (1 - k * (5 * s2 - 3));
  double v = sqrt(y[3] * y[3] + y[4] * y[4] + y[5] * y[5]), rho = 0, sound = 1, p = 0, q = 0, b = 0, push = 0;
  if (v == 0) v = 1e-9;
  double sx = y[3], sy = y[4], sz = y[5], s = v; /* through the air */
  if (f->blows) {
    double a = (h + 1000.0) / 100.0;
    if (a < 0) a = 0;
    if (a > f->blows - 1.001) a = f->blows - 1.001;
    long i = (long)a;
    double e = f->wind_e[i] + (a - i) * (f->wind_e[i + 1] - f->wind_e[i]), o = f->wind_n[i] + (a - i) * (f->wind_n[i + 1] - f->wind_n[i]), flat = sqrt(y[0] * y[0] + y[1] * y[1]);
    sx = y[3] + (e * y[1] + o * y[2] * y[0] / d) / flat; sy = y[4] - (e * y[0] - o * y[2] * y[1] / d) / flat; sz = y[5] - o * flat / d;
    s = sqrt(sx * sx + sy * sy + sz * sz);
    if (s == 0) s = 1e-9;
  }
  if (f->layers) { air_at(f, h, &rho, &sound); q = 0.5 * rho * s * s; p = rho * sound * sound / f->gamma; }
  double ux = 0, uy = 0, uz = 0, flow = 0;
  if (n) {
    push = (f->one - p * f->loss) * share * n / y[6];
    if (aim) { ux = aim[0]; uy = aim[1]; uz = aim[2]; } else { ux = -y[3] / v; uy = -y[4] / v; uz = -y[5] / v; }
    if (q > 1.0) { double left = 1.0 - push * y[6] / (q * f->area); if (left > 0) b = left * q * f->area * curve7(s / sound) / y[6] / s; }
    flow = -f->flow * n * share;
  } else if (rho > 0) b = q * f->area * curve7(s / sound) / y[6] / s;
  out[0] = y[3]; out[1] = y[4]; out[2] = y[5];
  out[3] = ax + push * ux - b * sx; out[4] = ay + push * uy - b * sy; out[5] = az + push * uz - b * sz; out[6] = flow;
  *press = q; *load = (push + b * s) / 9.80665;
}

static void fall_step(const Down *f, double *y, double dt, long n, double share, const double *aim, double *press, double *load) {
  double a[7], b[7], c[7], d[7], z[7], u, w;
  fall_rate(f, y, n, share, aim, a, press, load);
  for (int i = 0; i < 7; i++) z[i] = y[i] + dt / 2 * a[i];
  fall_rate(f, z, n, share, aim, b, &u, &w);
  for (int i = 0; i < 7; i++) z[i] = y[i] + dt / 2 * b[i];
  fall_rate(f, z, n, share, aim, c, &u, &w);
  for (int i = 0; i < 7; i++) z[i] = y[i] + dt * c[i];
  fall_rate(f, z, n, share, aim, d, &u, &w);
  for (int i = 0; i < 7; i++) y[i] += dt / 6 * (a[i] + 2 * b[i] + 2 * c[i] + d[i]);
}

static double rises(const double *y, double d) { return (y[0] * y[3] + y[1] * y[4] + y[2] * y[5]) / d; }

/* io: y[7], t, press, load */
void swift_down(const Down *f, double *io, double to, double press) {
  double q, g;
  io[8] = io[9] = 0;
  for (int i = 0; i < 6000; i++) {
    double d, h = level(f, io, &d), up = rises(io, d);
    if (up < 0 && h <= to) break;
    if (up < 0 && press < 1e8 && f->layers) {
      double rho, sound;
      air_at(f, h, &rho, &sound);
      double p = 0.5 * rho * (io[3] * io[3] + io[4] * io[4] + io[5] * io[5]);
      if (p >= press) break;
      if (p > 0.3 * press) { double near = log(press / (p > 1e-9 ? p : 1e-9)) * 5000.0; if (near < 20.0) near = 20.0; if (h - near > to) to = h - near; }
    }
    double dt = h > 90e3 ? 2.0 : h > 45e3 ? 1.0 : 0.4;
    if (up < 0 && (h - to) / -up < 2 * dt) { double e = (h - to) / -up; if (e < 0.01) e = 0.01; if (e < dt) dt = e; }
    fall_step(f, io, dt, 0, 0, 0, &q, &g);
    if (q > io[8]) io[8] = q;
    if (g > io[9]) io[9] = g;
    io[7] += dt;
    if (h < f->ground - 50) break;
  }
}

void swift_burn(const Down *f, double *io, double seconds, long n, double share, const double *aim, double step) {
  double q, g;
  long k = (long)ceil(seconds / step);
  if (k < 1) k = 1;
  if (seconds > 0) for (long i = 0; i < k; i++) { fall_step(f, io, seconds / k, n, share, aim, &q, &g); io[7] += seconds / k; }
}

static double stop_(const Down *f, double *y, double *t, double step) {
  double q, g, d;
  for (int i = 0; i < 2000; i++) {
    double v = sqrt(y[3] * y[3] + y[4] * y[4] + y[5] * y[5]);
    long n = v > f->slow && f->first > f->land ? f->first : f->land;
    double a = n * f->share * f->one / y[6], dt = (v - f->hard) / (a - 9.0 > 1.0 ? a - 9.0 : 1.0) * 0.5;
    if (dt < 0.004) dt = 0.004;
    if (dt > step) dt = step;
    if (n > f->land) { double e = (v - f->slow) / (a - 9.0 > 1.0 ? a - 9.0 : 1.0); if (e < 0.004) e = 0.004; if (e < dt) dt = e; }
    double h = level(f, y, &d);
    if (rises(y, d) > -f->hard || v < f->hard * 1.05 || h < f->ground - 3000 || y[6] < 0.3 * f->dry) break;
    fall_step(f, y, dt, n, f->share, 0, &q, &g);
    *t += dt;
  }
  return level(f, y, &d) - f->ground;
}

#define SEEN 3000
/* The last burn, lit at the one moment from which it stops at the ground. io as above; returns when it was lit, -1 if these engines cannot do it. */
double swift_last(const Down *f, double *io) {
  static _Thread_local double way[SEEN][10];
  double q, g, most = 0, load = 0, d;
  long n = 0;
  for (; n < SEEN; n++) {
    if (level(f, io, &d) <= f->ground + 5) break;
    memcpy(way[n], io, 8 * sizeof(double));
    way[n][8] = most; way[n][9] = load;
    fall_step(f, io, 0.4, 0, 0, 0, &q, &g);
    if (q > most) most = q;
    if (g > load) load = g;
    io[7] += 0.4;
  }
  io[8] = most; io[9] = load;
  if (n < 3) return io[7];
  double y[7], t;
#define OVER(i) (memcpy(y, way[i], sizeof y), t = way[i][7], stop_(f, y, &t, 0.5))
  long hi = n - 1, lo = n - 1;
  while (lo > 0 && OVER(lo) <= 0) {
    hi = lo; lo = lo > 4 ? lo - 4 : 0;
    if (level(f, way[lo], &d) > 25e3) return -1;
  }
  while (hi - lo > 1) { long i = (lo + hi) / 2; if (OVER(i) > 0) lo = i; else hi = i; }
  double a = 0, b = 0.4, fa, fb, c = 0, z[7], m;
  memcpy(y, way[lo], sizeof y); t = 0; fa = stop_(f, y, &t, 0.25);
  memcpy(y, way[hi], sizeof y); t = 0; fb = stop_(f, y, &t, 0.25);
  for (int i = 0; i < 12; i++) {
    c = a + (b - a) * (fa > 0 && 0 > fb && fb > -500 && i % 3 != 2 ? fa / (fa - fb) : 0.5);
    memcpy(z, way[lo], sizeof z);
    fall_step(f, z, c, 0, 0, 0, &q, &g);
    memcpy(y, z, sizeof y); t = 0;
    m = stop_(f, y, &t, 0.25);
    if (fabs(m) < 0.2) break;
    if (m > 0) { a = c; fa = m; } else { b = c; fb = m; }
  }
  double lit = way[lo][7] + c;
  io[8] = way[lo][8]; io[9] = way[lo][9];
  memcpy(io, z, sizeof z);
  t = lit;
  stop_(f, io, &t, 0.25);
  io[7] = t;
  return lit;
}
