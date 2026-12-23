/* A small PS2-flavoured triangle rasterizer.
 *
 * Perspective-correct, z-buffered, nearest-sampled textures, per-vertex colour,
 * fog that fades into whatever is already behind the pixel, and four blend
 * modes. No dependencies. Built as a shared library and driven from scene.py.
 *
 *   gcc -O3 -march=native -ffast-math -shared -fPIC -o raster.so raster.c -lm
 */
#include <math.h>
#include <string.h>

enum { V = 9 }; /* floats per vertex: x y z (view space, z forward) u v r g b a */
enum { OPAQUE = 0, CUTOUT = 1, ADD = 2, ALPHA = 3 };

typedef struct {
    float *rgb;        /* W*H*3 */
    float *depth;      /* W*H, stores 1/z, 0 = infinitely far */
    const float *back; /* W*H*3, the sky the fog fades into */
    int w, h;
    float fx, fy, cx, cy, near;
    float fog_start, fog_density;
} Target;

typedef struct {
    float x, y, iz, a[V - 3]; /* screen position, 1/z, attributes divided by z */
} P;

static inline float edge(const P *a, const P *b, float x, float y) {
    return (b->x - a->x) * (y - a->y) - (b->y - a->y) * (x - a->x);
}

static void fill(Target *t, P a, P b, P c, const float *tex, int tw, int th,
                 int blend, int ztest, int zwrite, float bias) {
    float area = edge(&a, &b, c.x, c.y);
    if (area == 0 || !isfinite(area)) return;
    if (area < 0) { P s = b; b = c; c = s; area = -area; }
    int x0 = (int)floorf(fminf(a.x, fminf(b.x, c.x)));
    int x1 = (int)ceilf(fmaxf(a.x, fmaxf(b.x, c.x)));
    int y0 = (int)floorf(fminf(a.y, fminf(b.y, c.y)));
    int y1 = (int)ceilf(fmaxf(a.y, fmaxf(b.y, c.y)));
    if (x0 < 0) x0 = 0;
    if (y0 < 0) y0 = 0;
    if (x1 > t->w) x1 = t->w;
    if (y1 > t->h) y1 = t->h;
    float inv = 1.0f / area;
    /* top-left rule, so shared edges are drawn exactly once */
    int ta = (c.y - b.y) < 0 || ((c.y == b.y) && (c.x - b.x) > 0);
    int tb = (a.y - c.y) < 0 || ((a.y == c.y) && (a.x - c.x) > 0);
    int tc = (b.y - a.y) < 0 || ((b.y == a.y) && (b.x - a.x) > 0);
    for (int y = y0; y < y1; y++) {
        float py = y + 0.5f;
        for (int x = x0; x < x1; x++) {
            float px = x + 0.5f;
            float wa = edge(&b, &c, px, py), wb = edge(&c, &a, px, py), wc = edge(&a, &b, px, py);
            if (wa < 0 || wb < 0 || wc < 0) continue;
            if ((wa == 0 && !ta) || (wb == 0 && !tb) || (wc == 0 && !tc)) continue;
            wa *= inv; wb *= inv; wc *= inv;
            float iz = wa * a.iz + wb * b.iz + wc * c.iz;
            int i = y * t->w + x;
            if (ztest && iz * (1.0f + bias) < t->depth[i]) continue;
            float z = 1.0f / iz, at[V - 3];
            for (int k = 0; k < V - 3; k++) at[k] = (wa * a.a[k] + wb * b.a[k] + wc * c.a[k]) * z;
            float r = at[2], g = at[3], bl = at[4], al = at[5];
            if (tex) {
                int u = (int)floorf(at[0] * tw), v = (int)floorf(at[1] * th);
                u %= tw; if (u < 0) u += tw;
                v %= th; if (v < 0) v += th;
                const float *q = tex + 4 * (v * tw + u);
                if (blend == CUTOUT && q[3] < 0.5f) continue;
                r *= q[0]; g *= q[1]; bl *= q[2]; al *= q[3];
            }
            float f = 0;
            if (t->fog_density > 0 && z > t->fog_start) f = 1.0f - expf(-t->fog_density * (z - t->fog_start));
            float *o = t->rgb + 3 * i;
            const float *bk = t->back + 3 * i;
            if (blend == ADD) {
                float k = al * (1.0f - f);
                o[0] += r * k; o[1] += g * k; o[2] += bl * k;
            } else {
                r += (bk[0] - r) * f; g += (bk[1] - g) * f; bl += (bk[2] - bl) * f;
                if (blend == ALPHA) {
                    o[0] += (r - o[0]) * al; o[1] += (g - o[1]) * al; o[2] += (bl - o[2]) * al;
                } else { o[0] = r; o[1] = g; o[2] = bl; }
            }
            if (zwrite) t->depth[i] = iz;
        }
    }
}

/* Draw n triangles given as n*3*V floats in view space. */
void draw(Target *t, const float *v, int n, const float *tex, int tw, int th,
          int blend, int ztest, int zwrite, float bias) {
    for (int i = 0; i < n; i++, v += 3 * V) {
        float poly[4][V];
        int m = 0;
        for (int k = 0; k < 3; k++) { /* clip against the near plane */
            const float *p = v + k * V, *q = v + ((k + 1) % 3) * V;
            int pin = p[2] > t->near, qin = q[2] > t->near;
            if (pin) memcpy(poly[m++], p, sizeof(float) * V);
            if (pin != qin) {
                float s = (t->near - p[2]) / (q[2] - p[2]);
                for (int j = 0; j < V; j++) poly[m][j] = p[j] + (q[j] - p[j]) * s;
                poly[m++][2] = t->near;
            }
        }
        if (m < 3) continue;
        P s[4];
        for (int k = 0; k < m; k++) {
            float iz = 1.0f / poly[k][2];
            s[k].x = t->cx + t->fx * poly[k][0] * iz;
            s[k].y = t->cy - t->fy * poly[k][1] * iz;
            s[k].iz = iz;
            for (int j = 3; j < V; j++) s[k].a[j - 3] = poly[k][j] * iz;
        }
        fill(t, s[0], s[1], s[2], tex, tw, th, blend, ztest, zwrite, bias);
        if (m == 4) fill(t, s[0], s[2], s[3], tex, tw, th, blend, ztest, zwrite, bias);
    }
}
