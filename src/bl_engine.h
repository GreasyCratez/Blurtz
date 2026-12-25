// Blurtz engine: a box of two oscillators that argue, and the two resonant peaks that let you hear it.
// No allocation, locks, files or logging anywhere in here; buffers are members sized in the constructor.
//
// How the box works (all of it at four times the sample rate; one Box = one voice, up to three run side by side)
//   SOURCE A and B are triangle oscillators from one cycle in 50 seconds up to 8 kHz. Each also has a square.
//   The two "rung" circuits are shift registers of 3 to 16 bits (4 as built by the instrument that inspired this one).
//     register A moves one place on every edge of A's square and takes in B's square (0 or 1);
//     register B moves on every edge of B's square and takes in A's.
//     Twist mixes the bit that falls out of the far end into the bit going in (exclusive or), so a pattern that starts
//     to repeat turns inside out. Loop is the chance that the old bit simply goes round again: at 100 % the pattern is held.
//     The last three bits are read as a number 0-7: a stepped voltage. That is the "rung".
//   The COMPARATOR asks "is A's triangle above B's?" and answers with a pulse wave whose widths never settle.
//   HOLD is a sample and hold that takes the mean of the two rungs whenever that answer changes.
//   Rungs and hold bend the pitch of both oscillators, which changes when the registers move and what they take in:
//   that loop is the whole trick. It is deterministic, and it does not repeat.
//   The pulse wave goes into TWIN PEAKS: two resonant low-passes of three poles each, one subtracted from the other.
//   What is left is the band between them with a peak at either edge. A slow pulse makes them ring like struck glass;
//   a fast one is a tone that they colour. The rungs move the peaks as well.
//
// What is ours: the registers and the hold can step on the MPC's tempo instead; rates and peaks can be drawn to the
// nearest note of a scale; Seed + Restart make a phrase start the same way each time; Pluck opens the box only for a
// moment on a step (or on a step whose bit is 1, which makes rhythm); Sub follows one of the four pitches in the bass.
//
// Peaks in tune. Three equal poles with feedback k ring at sqrt(3)/2 * c * wc with c = cbrt(k), and die at
// (1 - c/2) * wc, so Q = 0.866 c / (2 - c). The code works backwards: from the wanted Q to c, and from the wanted
// ringing frequency to wc (through the tangent, so it holds up to the top octave).
#pragma once
#include "bl_params.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>

namespace bl {
constexpr int TICK = 16, OS = 4, MAXBOX = 3;
constexpr float kPi = 3.14159265358979f, kTwoPi = 6.28318530717959f;
typedef std::array<float, Count> Patch;

inline float clampf(float x, float lo, float hi) { return x < hi ? (x > lo ? x : lo) : hi; } // NaN comes out as hi
inline float sat(float x) { return clampf(x, 0.0f, 1.0f); }
inline float lerp(float a, float b, float t) { return a + t * (b - a); }
inline float softClip(float x) {
    x = clampf(x, -1.5f, 1.5f);
    return x - (4.0f / 27.0f) * x * x * x; // reaches 1.0 at 1.5, slope 1 at 0
}
inline float fastSin(float phase01) { // sin(2 pi phase), parabolic, within about 0.1 %
    float x = phase01 - float(int(phase01 + 1024.0f) - 1024);     // no floor(): on ARM and plain x86 it is a call
    x = 2.0f * x - 1.0f;
    float y = 4.0f * x * (1.0f - std::fabs(x));
    return -(0.225f * (y * std::fabs(y) - y) + y);
}
inline float exp2f_(float x) {        // 2^x within 0.2 cent
    x = clampf(x, -40.0f, 40.0f);
    const int whole = int(x + 64.0f) - 64;
    const float f = x - float(whole);
    float p = 1.0f + f * (0.69314718f + f * (0.24022651f + f * (0.05550411f + f * (0.00961813f + f * 0.00150407f))));
    union { int32_t i; float v; } u;
    u.i = (whole + 127) << 23;
    return u.v * p;
}
inline uint32_t hash32(uint32_t x) {
    x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16;
    return x;
}
struct Rng {
    uint32_t s = 1;
    void seed(uint32_t v) { s = hash32(v * 2654435761u + 77u); if (!s) s = 1; }
    uint32_t next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
    float uni() { return float(next() >> 8) * (1.0f / 16777216.0f); }
    float bi() { return 2.0f * uni() - 1.0f; }
};
inline float hzToSemi(float hz) { return 12.0f * std::log2(hz * (1.0f / 440.0f)) + 69.0f; }
inline float semiToHz(float s) { return 440.0f * exp2f_((s - 69.0f) * (1.0f / 12.0f)); }

// Which notes a scale has, as a table: for each of the 12 places above the root, the nearest note of the scale.
struct Scale {
    int near12[12]; bool on = false; int root = 0;
    void set(int kind, int rootNote) {
        static const uint16_t sets[13] = {0xfff, 0xfff, 0xab5, 0x5ad, 0x6ad, 0x5ab, 0x9ad, 0x295, 0x4a9, 0x4e9, 0x555, 0x081, 0x001};
        on = kind > 0; root = rootNote;
        uint16_t m = sets[kind];
        for (int i = 0; i < 12; i++)
            for (int d = 0; d < 12; d++) {                    // the closest one, the lower of two equally close
                if (m >> ((i - d + 24) % 12) & 1) { near12[i] = i - d; break; }
                if (m >> ((i + d) % 12) & 1) { near12[i] = i + d; break; }
            }
    }
    float snap(float semi) const {
        if (!on) return semi;
        int n = int(semi + 512.5f) - 512 - root;
        int o = n >= 0 ? n / 12 : -((11 - n) / 12), k = n - 12 * o;
        return float(root + 12 * o + near12[k]);
    }
};

// A grid of the MPC's tempo with swing: which step are we on at `beats`?
struct Grid {
    float unit = 0;                                        // steps in a quarter note, 0 = not on the grid
    long last = 0; float lastUnit = -1;
    static long at(double beats, float unit, float swing) {
        double x = beats * unit, f = std::floor(x);
        long k = long(f);
        if ((k & 1) && x - f < 0.5 * swing) k--;           // the off-beat steps come late
        return k;
    }
    bool step(double beats, float swing) {                 // true when a new step has begun
        if (unit <= 0) { lastUnit = 0; return false; }
        long k = at(beats, unit, swing);
        if (unit != lastUnit) { lastUnit = unit; last = k; return false; }
        bool hit = k != last;
        last = k;
        return hit;
    }
    // The frame (0..n-1) on which a new step begins between beats and beats + n * per, or -1.
    int find(double beats, double per, int n, float swing) {
        const long was = last; const float unitWas = lastUnit;
        if (!step(beats + per * n, swing) || unitWas != unit) return -1;
        for (int i = 0; i < n; i++) if (at(beats + per * (i + 1), unit, swing) != was) return i;
        return n - 1;
    }
};

// Everything the boxes need from the parameters, worked out once a block.
struct Ctl {
    float sr = 44100, fs = 176400;
    float semiA = 0, semiB = 0, semi1 = 0, semi2 = 0;      // the four knobs, in semitones (MIDI scale)
    float rungA = 0, rungB = 0, holdA = 0, holdB = 0, rung1 = 0, rung2 = 0, spread = 0;    // semitones at full rung
    float crossA = 0, crossB = 0;                          // octaves
    float q = 10, mix = 1, loop = 0;
    float swing = 0, unitA = 0, unitB = 0, unitH = 0; int holdBy = 0;       // 0 wild, 1 step A, 2 step B, 3 grid
    int length = 4, steps = 0, holdSrc = 0; bool twist = true;
    Scale scale; bool snapRates = true, snapPeaks = true;
    float slew = 1, drift = 0; int seed = 1; bool restart = false;
    int mode = 0; float gain1 = 1, gain2 = 1, grit = 0, bite = 1, biteComp = 1;
    int src2 = 0; float bias = 0, edge = 0, howl = 0;
    float pluck = 0, pluckDec = 0, ptone = 0; int pfrom = 0;
    float sub = 0, subShape = 0, subGate = 1; int subFrom = 0;
    float atk = 1, rel = 1, vel = 0;
    float trackRate = 1, trackPeak = 1, glide = 1, differ = 0, width = 0;
};

// One of the two peaks: three equal zero-delay poles in a loop with a soft limiter.
struct Peak {
    float s1 = 0, s2 = 0, s3 = 0, y2 = 0;
    void clear() { s1 = s2 = s3 = y2 = 0; }
    float run(float x, float w, float k) {                 // w = tan(pi fc / fs)
        const float a = 1.0f / (1.0f + w), g = w * a;
        const float b1 = s1 * a, b2 = s2 * a, b3 = s3 * a;
        const float rest = g * (g * b1 + b2) + b3;         // what comes out if nothing goes in
        const float num = x - k * rest, den = 1.0f + k * g * g * g;
        const float u = num / std::sqrt(den * den + 0.10f * num * num);        // = v / sqrt(1 + v^2 / 10), v = num / den: the loop runs out of headroom softly
        float v = (u - s1) * g, y = v + s1; s1 = y + v;
        v = (y - s2) * g; y = v + s2; s2 = y + v; y2 = y;
        v = (y - s3) * g; y = v + s3; s3 = y + v;
        return y;
    }
};

struct Hands { float bend = 0, chaos = 1, pokeRate = 0, pokePeak = 0; };       // semitones, factor, semitones

struct Box {
    int index = 0;
    // the note this box answers to
    float pitch = 0, pitchTo = 0, vel = 1, env = 0; bool open = false;         // pitch: semitones from C3 (60)
    // the sources
    float phA = 0, phB = 0, tA = 0, tB = 0, cmp = 0;
    uint32_t regA = 0, regB = 0;
    float rA = 0, rB = 0, hold = 0;
    float sA = 0, sB = 0, s1 = 0, s2 = 0, goA = 0, goB = 0, go1 = 0, go2 = 0;  // semitones: now, and where they are going
    float hzA = 1, hzB = 1, hz1 = 100, hz2 = 100;
    float edgeLp = 0, src = 0, noise = 0, back = 0, dcOut = 0;
    Peak p1, p2;
    float gate = 0, lpL = 0, lpR = 0;
    float subPh = 0, subHz = 0, subLp = 0;
    float walk[4] = {0, 0, 0, 0}, walkTo[4] = {0, 0, 0, 0}; int walkLeft = 0;
    float off[4] = {0, 0, 0, 0};                           // how this box differs from the first
    Rng rng;
    int plucks = 0;                                        // for the tests
    long stepsA = 0, stepsB = 0;

    bool awake() const { return open || env > 1e-5f; }
    void clear() {
        p1.clear(); p2.clear();
        env = gate = lpL = lpR = back = dcOut = edgeLp = subLp = 0; open = false;
    }
    void restart(const Ctl& c) {
        rng.seed(uint32_t(c.seed) * 131u + uint32_t(index) * 7919u);
        phA = rng.uni(); phB = rng.uni();
        regA = rng.next() & 0xffff; regB = rng.next() & 0xffff;
        tA = tri(phA); tB = tri(phB); cmp = tA > tB ? 1.0f : -1.0f;
        for (int i = 0; i < 4; i++) { walk[i] = walkTo[i] = 0; }
        walkLeft = 0;
        rA = read(c, regA); rB = read(c, regB); hold = 0.5f * (rA + rB);
    }
    static float tri(float p) { return 4.0f * std::fabs(p - 0.5f) - 1.0f; }
    static float read(const Ctl& c, uint32_t r) {
        const int n = c.length;
        const uint32_t a = r >> (n - 1) & 1, b = r >> (n - 2) & 1, d = r >> (n - 3) & 1;      // a fell in first
        if (c.steps == 0) return float(4 * a + 2 * b + d) * (2.0f / 7.0f) - 1.0f;
        if (c.steps == 1) return float(a + 2 * b + 4 * d) * (2.0f / 7.0f) - 1.0f;
        return float(8 * (r & 1) + 4 * a + 2 * b + d) * (2.0f / 15.0f) - 1.0f;
    }
    void shift(const Ctl& c, uint32_t& r, bool data) {
        const uint32_t old = r >> (c.length - 1) & 1;
        uint32_t in = data ? 1u : 0u;
        if (c.twist) in ^= old;
        if (c.loop > 0 && rng.uni() < c.loop) in = old;
        r = (r << 1 | in) & 0xffff;
    }
    void strike(const Ctl& c) { if (c.pluck > 0) { gate = 1.0f; plucks++; } }
    void stepA(const Ctl& c) {
        shift(c, regA, phB < 0.5f); rA = read(c, regA); stepsA++;
        const int f = c.pfrom;
        if (f == 0 || ((f == 3 || f == 5) && (regA & 1))) strike(c);
        if (c.holdBy == 1) sample(c);
        aim_ = true;
    }
    void stepB(const Ctl& c) {
        shift(c, regB, phA < 0.5f); rB = read(c, regB); stepsB++;
        const int f = c.pfrom;
        if (f == 1 || ((f == 4 || f == 5) && (regB & 1))) strike(c);
        if (c.holdBy == 2) sample(c);
        aim_ = true;
    }
    void sample(const Ctl& c) {
        hold = c.holdSrc == 0 ? 0.5f * (rA + rB) : c.holdSrc == 1 ? tB : rng.bi();
        if (c.pfrom == 2) strike(c);
        aim_ = true;
    }
    void aim(const Ctl& c, const Hands& h) {               // where the four pitches should be now
        const float ch = h.chaos;
        float a = c.semiA + pitch * c.trackRate + h.bend + h.pokeRate + ch * (c.rungA * rA + c.holdA * hold) + off[0] + walk[0];
        float b = c.semiB + pitch * c.trackRate + h.bend + h.pokeRate + ch * (c.rungB * rB + c.holdB * hold) + off[1] + walk[1];
        float x = c.semi1 + pitch * c.trackPeak + h.bend + h.pokePeak + ch * (c.rung1 * rA - c.spread * hold) + off[2];
        float y = c.semi2 + pitch * c.trackPeak + h.bend + h.pokePeak + ch * (c.rung2 * rB + c.spread * hold) + off[3];
        if (c.snapRates) { a = c.scale.snap(a); b = c.scale.snap(b); }
        if (c.snapPeaks) { x = c.scale.snap(x); y = c.scale.snap(y); }
        goA = a; goB = b;
        go1 = clampf(x + walk[2], 12.0f, 135.0f); go2 = clampf(y + walk[3], 12.0f, 135.0f);
        aim_ = false;
    }
    void tick(const Ctl& c, const Hands& h, int n) {       // once per TICK, before render
        pitch += (pitchTo - pitch) * c.glide;
        if ((walkLeft -= n) <= 0) {                        // the drift: a new place to wander to about twice a second
            walkLeft = int(c.sr * (0.3f + 0.4f * rng.uni()));
            for (float& w : walkTo) w = c.drift * rng.bi();
        }
        for (int i = 0; i < 4; i++) walk[i] += (walkTo[i] - walk[i]) * (4.0f * n / c.sr);
        aim(c, h);
    }

    // n output frames; adds OS * n frames at the high rate to L and R. a, b, s: the frame a grid step falls on, or -1.
    void render(const Ctl& c, const Hands& h, float* L, float* R, int n, int ga, int gb, int gh, float gl, float gr) {
        const float incA = 1.0f / c.fs, semiOct = 1.0f / 12.0f;
        const float qc = 2.0f * c.q / (c.q + 0.8660254f), k = qc * qc * qc, tune = 1.0f / (0.8660254f * qc);
        const float piT = kPi / c.fs, slew = c.slew;
        const float level = lerp(1.0f, vel, c.vel);
        const float envTo = open ? 1.0f : 0.0f, envC = open ? c.atk : c.rel;
        const bool wildA = c.unitA <= 0, wildB = c.unitB <= 0;
        const float edgeC = kTwoPi * 900.0f / c.fs;
        const float w = c.width, share = 1.0f - w;
        const float subC = 1.0f - std::exp(-1.0f / (0.006f * c.sr));
        for (int i = 0; i < n; i++) {
            if (i == ga) stepA(c);
            if (i == gb) stepB(c);
            if (i == gh) sample(c);
            env += (envTo - env) * envC;
            const float amp = env * level;
            for (int o = 0; o < OS; o++) {
                if (aim_) aim(c, h);
                // each pitch slides to where it is going; its frequency is only worked out while it moves
                if (sA != goA) { sA = near_(sA + (goA - sA) * slew, goA); hzA = 440.0f * exp2f_((sA - 69.0f) * semiOct); }
                if (sB != goB) { sB = near_(sB + (goB - sB) * slew, goB); hzB = 440.0f * exp2f_((sB - 69.0f) * semiOct); }
                if (s1 != go1) { s1 = near_(s1 + (go1 - s1) * slew, go1); hz1 = 440.0f * exp2f_((s1 - 69.0f) * semiOct); }
                if (s2 != go2) { s2 = near_(s2 + (go2 - s2) * slew, go2); hz2 = 440.0f * exp2f_((s2 - 69.0f) * semiOct); }
                // the sources, each bent by the other's triangle
                float fA = hzA * incA, fB = hzB * incA;
                if (c.crossA > 0) fA *= exp2f_(c.crossA * tB);
                if (c.crossB > 0) fB *= exp2f_(c.crossB * tA);
                fA = fA < 0.11f ? fA : 0.11f; fB = fB < 0.11f ? fB : 0.11f;
                const bool upA = phA < 0.5f, upB = phB < 0.5f;
                phA += fA; if (phA >= 1.0f) phA -= 1.0f;
                phB += fB; if (phB >= 1.0f) phB -= 1.0f;
                const float d0 = tA - tB + c.bias;
                tA = tri(phA); tB = tri(phB);
                if (wildA && upA != (phA < 0.5f)) stepA(c);
                if (wildB && upB != (phB < 0.5f)) stepB(c);
                // the comparator, with the crossing placed between two samples
                const float d1 = tA - tB + c.bias;
                float pulse;
                if ((d0 > 0) == (d1 > 0)) pulse = d1 > 0 ? 1.0f : -1.0f;
                else {
                    const float t = d0 / (d0 - d1);        // 0..1: when it crossed
                    pulse = d1 > 0 ? 1.0f - 2.0f * t : 2.0f * t - 1.0f;
                    if (c.holdBy == 0) sample(c);
                }
                // what goes into the peaks
                float in = pulse;
                if (c.mix < 1.0f) {
                    float other = 0;
                    switch (c.src2) {
                    case 0: noise += 0.35f * (rng.bi() - noise); other = 2.2f * noise; break;
                    case 1: other = 1.4f * tA; break;
                    case 2: other = 1.4f * tB; break;
                    case 3: other = 1.8f * tA * tB; break;
                    case 4: other = rA - rB; break;
                    default: { float r = rng.uni(); noise *= 0.93f; if (r < 0.00025f) noise = 4.0f * (r * 8000.0f - 1.0f); other = noise; }
                    }
                    in = lerp(other, pulse, c.mix);
                }
                edgeLp += edgeC * (in - edgeLp);
                in -= c.edge * edgeLp;
                in = in * (1.0f + 0.6f * c.edge) + c.howl * back + 1e-18f;
                in *= c.bite; in = in / std::sqrt(1.0f + 0.25f * in * in);
                // the two peaks; each one's second pole bends its own frequency a little (Grit)
                const float f1 = hz1 * bend_(c.grit * p1.y2);
                const float f2 = hz2 * bend_(c.grit * p2.y2);
                float x1 = f1 * piT, x2 = f2 * piT;
                x1 = x1 < 0.42f ? x1 : 0.42f; x2 = x2 < 0.42f ? x2 : 0.42f;
                const float q1 = x1 * x1, q2 = x2 * x2;
                const float w1 = x1 * (1.0f + q1 * (0.3333333f + q1 * (0.1333333f + q1 * 0.0539683f))) * tune;
                const float w2 = x2 * (1.0f + q2 * (0.3333333f + q2 * (0.1333333f + q2 * 0.0539683f))) * tune;
                const float y1 = p1.run(in, w1, k) * c.gain1;
                const float y2 = p2.run(c.mode == 2 ? 0.8f * y1 : in, w2, k) * c.gain2;
                float l, r;
                if (c.mode == 0) { l = y1 - share * y2; r = share * y1 - y2; back = y1 - y2; }
                else if (c.mode == 1) { l = y1 + share * y2; r = share * y1 + y2; back = y1 + y2; }
                else { l = y2 + w * 0.7f * y1; r = y2 - w * 0.7f * y1; back = y2; }
                back = back / std::sqrt(1.0f + back * back);
                // Pluck: a door that opens on a step and closes by itself, darker as it does
                gate -= gate * c.pluckDec;
                if (c.pluck > 0) {
                    const float open01 = 1.0f - c.pluck + c.pluck * gate;
                    const float cf = 0.004f + (1.0f - c.ptone * c.pluck) * 0.9f + 0.6f * c.ptone * open01 * open01;
                    const float cc = cf < 1.0f ? cf : 1.0f;
                    lpL += cc * (l * open01 - lpL); lpR += cc * (r * open01 - lpR);
                    l = lpL; r = lpR;
                }
                if (index & 1) { const float t = l; l = r; r = t; }          // every other box is a mirror image
                L[i * OS + o] += l * amp * gl; R[i * OS + o] += r * amp * gr;
            }
            if (c.sub > 0) {                               // the sub: one source's pitch, folded into the bass
                float s = c.subFrom == 0 ? sA : c.subFrom == 1 ? sB : c.subFrom == 2 ? s1 : c.subFrom == 3 ? s2 : 60.0f + pitch + h.bend;
                s -= 12.0f * float(int((s - 28.0f) * semiOct + 64.0f) - 64);                              // E1 .. D#2
                subHz += (semiToHz(s) - subHz) * subC;
                subPh += subHz / c.sr; if (subPh >= 1.0f) subPh -= 1.0f;
                float y = fastSin(subPh), dr = 1.0f + 5.0f * c.subShape;
                y = y * dr / std::sqrt(1.0f + (dr * dr - 1.0f) * y * y);
                subLp += 0.12f * (y - subLp);
                const float open01 = c.pluck > 0 ? 1.0f - c.subGate + c.subGate * gate : 1.0f;
                subG_ += (open01 - subG_) * 0.02f;
                const float v = subLp * c.sub * amp * subG_;
                for (int o = 0; o < OS; o++) { L[i * OS + o] += v; R[i * OS + o] += v; }
            }
        }
    }

  private:
    static float near_(float x, float to) { return std::fabs(x - to) < 0.002f ? to : x; }        // a fifth of a cent: there
    static float bend_(float x) {                          // 2^x for the small bends of Grit, held to an octave and a half
        x = 0.69314718f * clampf(x, -1.5f, 1.5f);
        return 1.0f + x * (1.0f + x * (0.5f + x * (0.16666667f + x * 0.04166667f)));
    }
    bool aim_ = true;
    float subG_ = 1;
};

// Four times down to one: a 96-tap linear-phase low-pass (flat to about 15 kHz at 44.1, more than 80 dB down from 29 kHz).
typedef float V4 __attribute__((vector_size(16)));
struct Down {
    static constexpr int TAPS = 96;
    float h[TAPS], x[2][TAPS * 2] = {{0}}; int w = 0;
    Down() {
        double sum = 0;
        for (int i = 0; i < TAPS; i++) {
            double t = i - (TAPS - 1) / 2.0, fc = 0.1235, a = 2.0 * 3.14159265358979 * (i + 0.5) / TAPS;
            double win = 0.35875 - 0.48829 * std::cos(a) + 0.14128 * std::cos(2 * a) - 0.01168 * std::cos(3 * a);
            h[i] = float(win * std::sin(2 * 3.14159265358979 * fc * t) / (3.14159265358979 * t));
            sum += h[i];
        }
        for (float& v : h) v = float(v / sum);
    }
    void clear() { std::memset(x, 0, sizeof x); w = 0; }
    void run(const float* L, const float* R, float* l, float* r, int n) {
        for (int i = 0; i < n; i++) {
            for (int o = 0; o < OS; o++) {
                x[0][w] = x[0][w + TAPS] = L[i * OS + o]; x[1][w] = x[1][w + TAPS] = R[i * OS + o];
                w = w + 1 < TAPS ? w + 1 : 0;
            }
            const float *a = x[0] + w, *b = x[1] + w;
            V4 sa = {0, 0, 0, 0}, sb = {0, 0, 0, 0};       // four at a time: the window is symmetric, so its direction does not matter
            for (int j = 0; j < TAPS; j += 4) {
                V4 c, u, v;
                std::memcpy(&c, h + j, 16); std::memcpy(&u, a + j, 16); std::memcpy(&v, b + j, 16);
                sa += c * u; sb += c * v;
            }
            const float sl = sa[0] + sa[1] + sa[2] + sa[3], sr = sb[0] + sb[1] + sb[2] + sb[3];
            l[i] = sl; r[i] = sr;
        }
    }
};

// Keeps a box that suddenly shouts within reach: a fast-in, slow-out limiter on the pair of channels.
struct Leash {
    float env = 0;
    void run(float* l, float* r, int n, float sr) {
        const float up = 1.0f - std::exp(-1.0f / (0.0015f * sr)), down = 1.0f - std::exp(-1.0f / (0.18f * sr));
        for (int i = 0; i < n; i++) {
            float a = std::max(std::fabs(l[i]), std::fabs(r[i]));
            env += (a - env) * (a > env ? up : down);
            const float over = env * 2.0f - 1.0f;              // 1 dB more for every 3 or so above half scale, then flatter
            if (over > 0) { float g = (1.0f + 0.32f * over / (1.0f + 0.12f * over)) / (1.0f + over); l[i] *= g; r[i] *= g; }
        }
    }
};

// The effects: width, drive, tilt, chorus, ping-pong echo in time with the MPC, an eight-line reverb, a soft last stop.
struct Fx {
    static constexpr int kCh = 8192, kDl = 1 << 18, kRv = 16384;
    std::vector<float> ch[2], dl[2], rv[8], ap[4];
    int chW = 0, dlW = 0, rvW = 0, apW = 0;
    float chPh = 0, dlLp[2] = {0, 0}, rvLp[8] = {0}, rvPh = 0, lowS[2] = {0, 0}, highS[2] = {0, 0}, dlTime = 0, dc[2] = {0, 0};
    float sr = 44100;
    Fx() {
        for (auto& b : ch) b.assign(kCh, 0.0f);
        for (auto& b : dl) b.assign(kDl, 0.0f);
        for (auto& b : rv) b.assign(kRv, 0.0f);
        for (auto& b : ap) b.assign(2048, 0.0f);
    }
    void clear() {
        for (auto& b : ch) std::fill(b.begin(), b.end(), 0.0f);
        for (auto& b : dl) std::fill(b.begin(), b.end(), 0.0f);
        for (auto& b : rv) std::fill(b.begin(), b.end(), 0.0f);
        for (auto& b : ap) std::fill(b.begin(), b.end(), 0.0f);
        dlLp[0] = dlLp[1] = lowS[0] = lowS[1] = highS[0] = highS[1] = dc[0] = dc[1] = 0;
        for (float& v : rvLp) v = 0;
        dlTime = 0;
    }
    static float tap(const std::vector<float>& b, int w, float d, int mask) {
        int i = int(d);
        float f = d - i;
        float a = b[(w - i) & mask], c = b[(w - i - 1) & mask];
        return a + f * (c - a);
    }
    struct Set {
        float drive, chorus, chRate, chDepth, width, dMix, dSamples, dFb, dTone, rMix, rSize, rDamp, rMod, low, high, volume;
    };
    void process(float* L, float* R, int n, const Set& s) {
        const float k = sr / 44100.0f;
        static const float len[8] = {1423, 1637, 1877, 2141, 2399, 2687, 2957, 3251};
        static const float apLen[4] = {347, 113, 397, 131};
        float scale = (0.45f + 0.75f * s.rSize) * k;
        float t60 = 0.5f * std::pow(24.0f, s.rSize);
        float fb[8];
        for (int i = 0; i < 8; i++) fb[i] = std::pow(10.0f, -3.0f * len[i] * scale / (sr * t60));
        float damp = 0.08f + 0.8f * (1 - s.rDamp) * (1 - s.rDamp);
        damp = 1.0f - std::exp(-damp * 3.0f * 44100.0f / sr);
        float dCoef = 1.0f - std::exp(-kTwoPi * (300.0f * std::pow(40.0f, s.dTone)) / sr);
        float lowC = 1.0f - std::exp(-kTwoPi * 180.0f / sr), highC = 1.0f - std::exp(-kTwoPi * 4200.0f / sr);
        float dcC = 1.0f - std::exp(-kTwoPi * 12.0f / sr);
        float drv = 1.0f + 5.0f * s.drive * s.drive, comp = 1.0f / (1.0f + 1.6f * s.drive * s.drive);
        if (dlTime <= 0) dlTime = s.dSamples;
        const int LINE = 32;                               // the lines' slow movement is worked out this often, straight lines between
        float at[8] = {0}, go[8] = {0};
        const auto place = [&](int q, float ph) { return len[q] * scale + s.rMod * 9.0f * k * (1.0f + fastSin(ph + q * 0.125f)); };
        for (int i = 0; i < n; i++) {
            float l = L[i], r = R[i];
            dc[0] += dcC * (l - dc[0]); dc[1] += dcC * (r - dc[1]);       // the drive can leave a little DC: block it
            l -= dc[0]; r -= dc[1];
            float mid = 0.5f * (l + r), side = 0.5f * (l - r) * s.width;
            l = mid + side; r = mid - side;
            if (s.drive > 0) { l = softClip(l * drv) * comp; r = softClip(r * drv) * comp; }
            lowS[0] += lowC * (l - lowS[0]); lowS[1] += lowC * (r - lowS[1]);
            highS[0] += highC * (l - highS[0]); highS[1] += highC * (r - highS[1]);
            l += s.low * lowS[0] + s.high * (l - highS[0]);
            r += s.low * lowS[1] + s.high * (r - highS[1]);
            ch[0][chW] = l; ch[1][chW] = r;
            if (s.chorus > 0) {
                chPh += s.chRate / sr;
                if (chPh > 1) chPh -= 1;
                float base = 0.012f * sr, dep = 0.0045f * sr * s.chDepth;
                float a = tap(ch[0], chW, base + dep * fastSin(chPh), kCh - 1);
                float b = tap(ch[1], chW, base + dep * fastSin(chPh + 0.333f), kCh - 1);
                float c = tap(ch[0], chW, 1.6f * base + dep * fastSin(chPh + 0.666f), kCh - 1);
                float d = tap(ch[1], chW, 1.6f * base + dep * fastSin(chPh + 0.5f), kCh - 1);
                l = l * (1 - 0.3f * s.chorus) + s.chorus * 0.55f * (a + 0.6f * d);
                r = r * (1 - 0.3f * s.chorus) + s.chorus * 0.55f * (b + 0.6f * c);
            }
            chW = (chW + 1) & (kCh - 1);
            dlTime += (s.dSamples - dlTime) * 0.0005f;
            float dL = tap(dl[0], dlW, dlTime, kDl - 1), dR = tap(dl[1], dlW, dlTime, kDl - 1);
            dlLp[0] += dCoef * (dL - dlLp[0]); dlLp[1] += dCoef * (dR - dlLp[1]);
            dl[0][dlW] = (l + r) * 0.5f * (s.dMix > 0 ? 1.0f : 0.0f) + s.dFb * dlLp[1] + 1e-20f;
            dl[1][dlW] = s.dFb * dlLp[0] + 1e-20f;
            dlW = (dlW + 1) & (kDl - 1);
            l += s.dMix * dlLp[0]; r += s.dMix * dlLp[1];
            {
                float in[2] = {l, r};
                for (int q = 0; q < 4; q++) {
                    float d = apLen[q] * k;
                    float o = tap(ap[q], apW, d, 2047);
                    float v = in[q & 1] - 0.6f * o;
                    ap[q][apW] = v + 1e-20f;
                    in[q & 1] = o + 0.6f * v;
                }
                if (i % LINE == 0) {
                    const int m = std::min(LINE, n - i);
                    const float to = rvPh + 0.31f / sr * m;
                    for (int q = 0; q < 8; q++) { at[q] = place(q, rvPh); go[q] = (place(q, to) - at[q]) / m; }
                    rvPh = to > 1 ? to - 1 : to;
                }
                float o[8];
                for (int q = 0; q < 8; q++) {
                    float v = tap(rv[q], rvW, at[q], kRv - 1);
                    at[q] += go[q];
                    rvLp[q] += damp * (v - rvLp[q]);
                    o[q] = rvLp[q];
                }
                float wl = 0.5f * (o[0] - o[2] + o[4] - o[6]), wr = 0.5f * (o[1] - o[3] + o[5] - o[7]);
                for (int step = 1; step < 8; step <<= 1)
                    for (int a = 0; a < 8; a += step << 1)
                        for (int b = a; b < a + step; b++) {
                            float u = o[b], v = o[b + step];
                            o[b] = u + v; o[b + step] = u - v;
                        }
                for (int q = 0; q < 8; q++) rv[q][rvW] = in[q & 1] * 0.5f + o[q] * 0.35355339f * fb[q] + 1e-20f;
                l += s.rMix * wl; r += s.rMix * wr;
            }
            apW = (apW + 1) & 2047;
            rvW = (rvW + 1) & (kRv - 1);
            L[i] = softClip(l * s.volume);
            R[i] = softClip(r * s.volume);
        }
    }
};
} // namespace bl
