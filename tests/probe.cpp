// Blurtz engine probe: runs the real plugin class with no host.   build/probe <part>   (tools/probe.py runs all parts)
// peaks    the two peaks ring at the frequency on the knob and die at the rate Resonance asks for
// rates    the oscillators run at the frequency on the knob; the pulse wave stays clean at audio rate
// clocks   registers step on the MPC's tempo, free-running and following the song position, swing included
// memory   Loop holds a pattern, Seed + Restart repeat a phrase, the box does not repeat by itself, Twist and Steps
// scales   with a scale on, every rate and peak is one of its notes
// keys     Keys, Latch, MPC Play, Always, pedal, Swarm sharing out a chord
// display  quiet after a load, inside its budget, on film-strip frames, asleep in silence
// mutate   Mutate changes only the box's knobs, Back returns them, both keys spring back
// pops     keys played again do not click louder than the sound itself
// bankN    a quarter of the factory programs each: finite, bounded, audible, balanced, silent after release
// stressN  random everything at 44.1 / 48 / 96 kHz
// speed    how much of one core of this computer it takes (the best of many short runs)
#define GC_PLUGIN_ENTRY(X)
#include "../src/Blurtz.cpp"
#include <chrono>
#include <cstdio>
#include <cstdlib>
using E = mpc::MidiEvent;
using Clock = std::chrono::steady_clock;

static void check(bool ok, const char* label) {
    if (!ok) { std::fprintf(stderr, "FAIL %s\n", label); std::exit(1); }
}
static Blurtz* plugin;
static float L[512], R[512], *out[] = {L, R};
static double rate = 44100, spent = 0, bpm = 120, ppq = 0;
static bool playing = false, record = false;
static std::vector<float> tape;

static void block(int n, std::initializer_list<E> events = {}) {
    mpc::ProcessContext c;
    c.outputs = out; c.numOutputs = 2; c.numFrames = n;
    c.midi = events.begin(); c.numMidiEvents = int(events.size());
    c.sampleRate = rate;
    c.transport.valid = true; c.transport.tempoValid = true; c.transport.bpm = bpm;
    c.transport.playing = playing; c.transport.ppqValid = playing; c.transport.ppqPos = ppq;
    auto start = Clock::now();
    plugin->process(c);
    spent += std::chrono::duration<double>(Clock::now() - start).count();
    if (playing) ppq += n * bpm / (60.0 * rate);
    for (int j = 0; j < n; j++) {
        check(std::isfinite(L[j]) && std::isfinite(R[j]), "finite");
        check(std::fabs(L[j]) <= 1.0f && std::fabs(R[j]) <= 1.0f, "bounded");
        if (record) { tape.push_back(L[j]); tape.push_back(R[j]); }
    }
}
static void run(double seconds) { for (long s = 0; s < long(seconds * rate); s += 128) block(128); }
static int programCalled(const char* name) {
    for (int i = 0; i < plugin->numPrograms(); i++)
        if (!std::strcmp(plugin->programName(i), name)) return i;
    check(false, name);
    return 0;
}
static void fresh(int program) {
    delete plugin;
    plugin = new Blurtz();
    plugin->prepare(rate, 512);
    plugin->setProgram(program);
    plugin->reset();
    playing = false; ppq = 0; tape.clear(); record = false;
}
static void bare() { fresh(0); fresh(programCalled("Bare Box")); }
static void setp(int id, float v) { plugin->set(id, v); }
static const Box& box(int i = 0) { return plugin->look(i); }

static double power(const std::vector<float>& x, double hz) {          // one bin, Hann
    double re = 0, im = 0, w = 2 * 3.14159265358979 * hz / rate; const int n = int(x.size());
    for (int i = 0; i < n; i++) { double a = 0.5 - 0.5 * std::cos(2 * 3.14159265358979 * i / n); re += a * x[i] * std::cos(w * i); im += a * x[i] * std::sin(w * i); }
    return (re * re + im * im) / (double(n) * n);
}
static double findPeak(const std::vector<float>& x, double around, double span) {
    double best = 0, at = around;
    for (int pass = 0; pass < 3; pass++) {
        double c = at, s = span / std::pow(8.0, pass);
        for (int i = -12; i <= 12; i++) { double hz = c * std::pow(2.0, s * i / 12.0), p = power(x, hz); if (p > best) { best = p; at = hz; } }
    }
    return at;
}

static void peaks() {
    for (float hz : {110.0f, 440.0f, 1760.0f, 5000.0f}) {
        bare();
        setp(kpeak1, hz); setp(kpeak2, hz * 1.9f); setp(kratea, 0.6f); setp(krateb, 0.02f); setp(kreso, 88); setp(kbite, 0); setp(kbalance, -100);
        block(128, {E::noteOn(0, 60, 127)});
        // wait for a strike, then listen to it ring
        for (int i = 0; i < 4000; i++) { block(64); if (std::fabs(L[0]) > 0.02f) break; }
        std::vector<float> x; for (int s = 0; s < 8192; s += 64) { block(64); x.insert(x.end(), L, L + 64); }
        double f = findPeak(x, hz, 0.3), ct = 1200 * std::log2(f / hz);
        // decay over the clean part of the ring
        auto lvl = [&](int a, int n) { double e = 0; for (int i = a; i < a + n; i++) e += x[i] * x[i]; return 10 * std::log10(e / n + 1e-20); };
        double q = 0.62 * std::pow(620.0, 0.88), perSec = 8.685889638 * 3.14159265358979 * f / q;
        double got = (lvl(500, 1000) - lvl(3500, 1000)) / (3000 / rate);
        std::printf("peaks: %.0f Hz rings at %.1f Hz (%+.1f cents), falls %.0f dB a second (%.0f expected)\n", hz, f, ct, got, perSec);
        check(std::fabs(ct) < 8, "a peak rings where its knob says");
        if (hz > 200 && hz < 3000) check(std::fabs(got - perSec) < 0.25 * perSec + 3, "Resonance sets the ring time");
    }
}
static void rates() {
    for (float hz : {0.5f, 7.0f, 220.0f, 3000.0f}) {
        bare(); setp(kratea, hz); setp(krateb, 0.02f); setp(kattack, 1);
        block(128, {E::noteOn(0, 60, 127)}); run(0.2);
        long a = box().stepsA; const double secs = hz < 5 ? 20 : 4; run(secs);
        double got = (box().stepsA - a) / (2.0 * secs);
        std::printf("rates: A at %.1f Hz runs at %.2f Hz\n", hz, got);
        check(std::fabs(got - hz) < 0.005 * hz + 0.06, "an oscillator runs at its knob");
    }
    // the pulse wave of a fast A against a nearly still B: what is not on a harmonic is alias
    bare(); setp(kratea, 1234.5f); setp(krateb, 0.02f); setp(kpeak1, 9000); setp(kpeak2, 60); setp(kreso, 0); setp(kbite, 0);
    block(128, {E::noteOn(0, 60, 127)}); run(0.5);
    std::vector<float> x; for (int s = 0; s < 16384; s += 128) { block(128); x.insert(x.end(), L, L + 128); }
    double on = 0, off = 0;
    for (int h = 1; h < 12; h++) on += power(x, 1234.5 * h);
    for (double f = 300; f < 15000; f += 61.7) { double d = std::fabs(f / 1234.5 - std::round(f / 1234.5)) * 1234.5; if (d > 60) off = std::max(off, power(x, f)); }
    std::printf("rates: pulse wave at 1234.5 Hz, loudest thing off its harmonics %.1f dB\n", 10 * std::log10(off / on));
    check(off / on < 1e-4, "the pulse wave stays clean");
}
static void clocks() {
    bare(); setp(kclocka, 6); setp(kclockb, 3); setp(kclockh, 5);              // 1/16, 1/4 at 120 = 8 and 2 a second
    block(128, {E::noteOn(0, 60, 100)}); long a = box().stepsA, b = box().stepsB; run(4);
    a = box().stepsA - a; b = box().stepsB - b;
    std::printf("clocks: free at 120 BPM, 4 s: A stepped %ld times (32), B %ld (8)\n", a, b);
    check(std::labs(a - 32) <= 1 && std::labs(b - 8) <= 1, "registers step on the tempo");
    // following the song: every step within a frame or two of its place, with and without swing
    for (float sw : {0.0f, 50.0f}) {
        bare(); setp(kclocka, 6); setp(kswing, sw); setp(kplay, 3); block(64);
        playing = true; ppq = 3.0; double worst = 0; int seen = 0; long was = box().stepsA;
        for (int i = 0; i < 40000; i++) {
            double at = ppq; block(4);
            if (box().stepsA != was) {
                was = box().stepsA; if (i < 10) continue;
                double st = at * 4, k = std::floor(st + 0.02), late = st - k; double due = (long(k) & 1) ? 0.5 * sw * 0.0066 : 0; seen++;
                worst = std::max(worst, std::fabs(late - due) / 4 * 60 / bpm * 1000);
            }
        }
        std::printf("clocks: following the song, swing %.0f %%: %d steps, worst %.2f ms off\n", sw, seen, worst);
        check(seen > 20 && worst < 0.25, "steps land on the song's grid");
    }
}
static std::vector<int> pattern(int n, double limit) {                         // register A's last three bits after each step
    std::vector<int> v; long was = box().stepsA;
    for (long i = 0; i < long(limit * rate / 32) && int(v.size()) < n; i++) { block(32); if (box().stepsA != was) { was = box().stepsA; v.push_back(int(box().regA & 7)); } }
    return v;
}
static void memory() {
    bare(); setp(kclocka, 8); setp(klength, 7); setp(kloop, 100); setp(krateb, 5.3f); setp(krungb, 50);
    block(32, {E::noteOn(0, 60, 100)});
    auto v = pattern(42, 10); int same = 0; for (int i = 7; i < 42; i++) same += v[i] == v[i - 7];
    std::printf("memory: Loop 100 %%, Length 7: %d of 35 steps repeat\n", same); check(same == 35, "Loop holds the pattern");
    setp(kloop, 0); v = pattern(70, 20); same = 0; for (int i = 7; i < 70; i++) same += v[i] == v[i - 7];
    std::printf("memory: Loop 0 %%: %d of 63 steps repeat\n", same); check(same < 45, "Loop 0 moves on");
    fresh(0); setp(krestart, 1); setp(kseed, 5); setp(kdrift, 0);
    std::vector<int> a, b, c;
    block(32, {E::noteOn(0, 60, 100)}); a = pattern(60, 30); block(32, {E::noteOff(0, 60)}); run(3.21);
    block(32, {E::noteOn(0, 60, 100)}); b = pattern(60, 30); block(32, {E::noteOff(0, 60)});
    setp(kseed, 6); block(32, {E::noteOn(0, 60, 100)}); c = pattern(60, 30);
    int ab = 0, ac = 0; for (int i = 0; i < 60; i++) { ab += a[i] == b[i]; ac += a[i] == c[i]; }
    std::printf("memory: the same seed gives %d of 60 steps the same, another seed %d\n", ab, ac);
    check(ab == 60 && ac < 45, "Seed + Restart repeat a phrase");
    // no short cycle: the wild box over 600 steps
    fresh(0); setp(kratea, 40); setp(krateb, 67); block(32, {E::noteOn(0, 60, 100)}); v = pattern(1200, 40);
    double best = 0; for (int lag = 4; lag < 200; lag++) { int s = 0; for (int i = 600; i < 1200; i++) s += v[i] == v[i - lag]; best = std::max(best, s / 600.0); }
    int used = 0; for (int k = 0; k < 8; k++) used += std::count(v.begin(), v.end(), k) > 20;
    std::printf("memory: wild, the closest it comes to repeating within 200 steps is %.0f %%; %d of 8 levels in use\n", 100 * best, used);
    check(best < 0.97 && used >= 7, "the box does not fall into a short loop");
}
static void scales() {
    static const uint16_t sets[13] = {0, 0xfff, 0xab5, 0x5ad, 0x6ad, 0x5ab, 0x9ad, 0x295, 0x4a9, 0x4e9, 0x555, 0x081, 0x001};
    int seen = 0;
    for (int sc = 1; sc < 13; sc++)
        for (int root : {0, 5, 11}) {
            fresh(0); setp(kscale, float(sc)); setp(kroot, float(root)); setp(kdrift, 0); setp(kratea, 15); setp(krateb, 23);
            block(64, {E::noteOn(0, 47 + sc, 100)});
            for (int i = 0; i < 1500; i++) {
                block(64);
                for (float s : {box().goA, box().goB, box().go1, box().go2}) {
                    int n = int(std::floor(s + 0.5f)); if (n <= 12 || n >= 135) continue;
                    check(std::fabs(s - n) < 1e-3f && (sets[sc] >> ((n - root + 120) % 12) & 1), "on a note of the scale"); seen++;
                }
            }
        }
    std::printf("scales: %d pitches over 12 scales and 3 roots, every one a note of its scale\n", seen);
}
static void keys() {
    auto open = [](int i = 0) { return box(i).open; };
    fresh(0); block(64); check(!open(), "Keys: closed without a key");
    block(64, {E::noteOn(0, 60, 100)}); check(open(), "Keys: open"); block(64, {E::cc(0, 64, 127)}); block(64, {E::noteOff(0, 60)}); check(open(), "the pedal holds");
    block(64, {E::cc(0, 64, 0)}); check(!open(), "pedal up lets go");
    fresh(0); setp(kplay, 1); block(64, {E::noteOn(0, 60, 100)}); block(64, {E::noteOff(0, 60)}); check(open(), "Latch stays");
    block(64, {E::noteOn(0, 65, 100)}); block(64, {E::noteOff(0, 65)}); check(open() && box().pitchTo == 5, "Latch moves to the new key");
    block(64, {E::noteOn(0, 65, 100)}); block(64, {E::noteOff(0, 65)}); check(!open(), "Latch: the same key again ends it");
    fresh(0); setp(kplay, 2); block(64); check(!open(), "MPC Play: closed while stopped"); playing = true; block(64); check(open(), "MPC Play: open while playing"); playing = false; block(64); check(!open(), "and closed again");
    fresh(0); setp(kplay, 3); block(64); check(open(), "Always");
    fresh(0); setp(kswarm, 2); block(64, {E::noteOn(0, 60, 100), E::noteOn(0, 64, 100), E::noteOn(0, 67, 100)}); block(64);
    check(box(0).pitchTo == 7 && box(1).pitchTo == 4 && box(2).pitchTo == 0, "a chord is shared out");
    block(64, {E::noteOff(0, 60), E::noteOff(0, 67)}); check(open(2) && box(2).pitchTo == 4, "what is left is played by all");
    block(64, {E::cc(0, 123, 0)}); check(!open(0) && !open(1), "all notes off");
    std::printf("keys: Keys, Latch, MPC Play, Always, pedal and Swarm behave\n");
}
static void display() {
    fresh(0); float last[Count];
    auto snap = [&] { for (int j = kSound; j < Count; j++) last[j] = plugin->get(j); };
    auto changed = [&] { int n = 0; for (int j = kSound; j < Count; j++) n += plugin->get(j) != last[j]; return n; };
    snap(); block(128, {E::noteOn(0, 60, 100)}); run(1.9); check(changed() == 0, "display quiet for 2 s after a load");
    int most = 0, total = 0; static const int top[kLive] = {15, 15, kEyeF - 1, kEyeF - 1, kMouthF - 1, kArmF - 1, kArmF - 1, kArmF - 1};
    for (int s = 0; s < int(6 * rate); s += 128) {
        snap(); block(128); int n = changed(); most = std::max(most, n); total += n;
        for (int j = 0; j < kLive; j++) { float f = plugin->get(kSound + j) * top[j]; check(std::fabs(f - std::round(f)) < 1e-3f, "pictures sit on frames"); }
    }
    std::printf("display: %.0f reports a second while it plays, at most %d in a block\n", total / 6.0, most);
    check(total > 60 && most <= 6 && total <= 6 * 90, "display moves, inside its budget");
    block(128, {E::noteOff(0, 60)}); run(20); check(plugin->get(keye1) == 0 && plugin->get(keye2) == 0 && plugin->get(kmouth) == 0, "asleep in silence");
}
static void mutate() {
    fresh(0); block(128, {E::noteOn(0, 60, 100)}); run(2.2);
    float a[Count], b[Count]; for (int j = 0; j < Count; j++) a[j] = plugin->get(j);
    int moved = 0, presses = 40;
    for (int k = 0; k < presses; k++) {
        setp(kmutate, 1); block(128); check(plugin->get(kmutate) == 0, "Mutate springs back");
        for (int j = 0; j < kSound; j++) if (std::fabs(plugin->get(j) - a[j]) > 1e-5f * std::fabs(a[j]) + 1e-6f) { moved++; check((j >= kratea && j < kloop) || j == kseed, "Mutate leaves the rest alone"); }
        for (int j = 0; j < kKnobs; j++) b[j] = plugin->get(j);
        setp(kundo, 1); block(128); check(plugin->get(kundo) == 0, "Back springs back");
        for (int j = 0; j < kKnobs; j++) { check(std::fabs(plugin->get(j) - a[j]) <= 1e-5f * std::fabs(a[j]) + 1e-6f, "Back returns every knob"); }      // a log knob is stored 0..1: rounding only
        setp(kundo, 1); block(128); for (int j = 0; j < kKnobs; j++) check(std::fabs(plugin->get(j) - b[j]) <= 1e-5f * std::fabs(b[j]) + 1e-6f, "Back again returns the mutation");
        setp(kundo, 1); block(128); run(0.05);
    }
    std::printf("mutate: %.1f knobs move on a press; Back returns all of them\n", double(moved) / presses); check(moved > 4 * presses, "Mutate is heard");
    double quiet = 99; for (int k = 0; k < 40; k++) {                          // a walk of mutations never goes silent
        setp(kmutate, 1); double e = 0; int n = 0; for (int s = 0; s < int(1.5 * rate); s += 128) { block(128); for (int i = 0; i < 128; i++, n++) e += L[i] * L[i] + R[i] * R[i]; }
        quiet = std::min(quiet, 10 * std::log10(e / (2.0 * n) + 1e-20));
    }
    std::printf("mutate: forty in a row, the quietest at %.1f dB\n", quiet); check(quiet > -55, "a mutated box still speaks");
}
static void pops() {
    fresh(programCalled("Tape Ghosts")); setp(kattack, 4); setp(krelease, 100); setp(krmix, 0); setp(kdmix, 0);
    float worst = 0, normal = 0, prev = 0;
    for (int hit = 0; hit < 24; hit++) {
        block(128, {E::noteOff(0, 57), E::noteOn(0, 57, 120)});
        for (int k = 0; k < 40; k++) { if (k) block(128); for (int i = 0; i < 128; i++) { float d = std::fabs(L[i] - prev); (k < 2 ? worst : normal) = std::max(k < 2 ? worst : normal, d); prev = L[i]; } }
    }
    std::printf("pops: largest step at a new key %.3f, elsewhere %.3f\n", worst, normal); check(worst < 1.6f * normal + 0.03f, "keys do not click");
}
static void wav(const std::string& path) {
    FILE* f = std::fopen(path.c_str(), "wb"); check(f, "wav file");
    uint32_t bytes = uint32_t(tape.size() * 2), sr = uint32_t(rate);
    auto u32 = [&](uint32_t v) { std::fwrite(&v, 4, 1, f); }; auto u16 = [&](uint16_t v) { std::fwrite(&v, 2, 1, f); };
    std::fwrite("RIFF", 4, 1, f); u32(36 + bytes); std::fwrite("WAVEfmt ", 8, 1, f); u32(16); u16(1); u16(2);
    u32(sr); u32(sr * 4); u16(4); u16(16); std::fwrite("data", 4, 1, f); u32(bytes);
    for (float s : tape) { int16_t v = int16_t(std::lround(clampf(s, -1, 1) * 32767)); std::fwrite(&v, 2, 1, f); }
    std::fclose(f);
}
static void programs(int part, bool wavs) {
    const std::string file = "build/levels" + std::to_string(part) + ".txt";
    FILE* levels = std::fopen(file.c_str(), "w"); check(levels, "levels file");
    for (int index = part; index < plugin->numPrograms(); index += 4) {
        fresh(index); const std::string name = plugin->programName(index);
        double eL = 0, eR = 0, tail = 0; float peak = 0; const double hold = 14; record = wavs; bpm = 100;
        block(128, {E::noteOn(0, 60, 100)});
        for (int s = 128; s < int(hold * rate); s += 128) {
            block(128);
            for (int i = 0; i < 128; i++) { eL += L[i] * L[i]; eR += R[i] * R[i]; peak = std::max(peak, std::max(std::fabs(L[i]), std::fabs(R[i]))); }
        }
        block(128, {E::noteOff(0, 60)}); run(4);
        if (wavs) wav("build/demo/" + name + ".wav");
        record = false; for (int s = 0; s < int(36 * rate); s += 512) block(512);
        for (int i = 0; i < 512; i++) tail = std::max(tail, double(std::fabs(L[i]) + std::fabs(R[i])));
        double rms = 10 * std::log10((eL + eR) / (2.0 * hold * rate) + 1e-20), bal = 10 * std::log10((eL + 1e-20) / (eR + 1e-20));
        std::printf("%-18s RMS %6.1f dB  peak %5.2f  L-R %+4.1f dB  rest %.1e\n", name.c_str(), rms, peak, bal, tail);
        std::fprintf(levels, "LEVEL\t%s\t%.2f\t%.3f\t%.2f\n", name.c_str(), rms, peak, bal);
        check(rms > -45, "audible"); check(peak < 0.98f, "under full scale"); check(std::fabs(bal) < 3.0, "balanced left and right"); check(tail < 2e-3, "silent 40 s after release");
    }
    std::fclose(levels);
}
static void stress(double sr) {
    uint32_t r = 22222 + uint32_t(sr); auto rnd = [&] { r = r * 1664525u + 1013904223u; return (r >> 8) * (1.0f / 16777216.0f); };
    rate = sr; fresh(0); int held[8] = {0};
    for (long s = 0; s < long(20 * sr);) {
        int n = 1 + int(rnd() * rnd() * 511);
        for (int k = 0; k < 6; k++) { int j = int(rnd() * kSound); const auto& d = plugin->param(j); float x = rnd(); x = x < 0.1f ? 0 : x > 0.9f ? 1 : x; setp(j, d.min + x * (d.max - d.min)); }
        if (rnd() < 0.02f) plugin->setProgram(int(rnd() * plugin->numPrograms()));
        if (rnd() < 0.004f) plugin->reset();
        if (rnd() < 0.01f) { playing = !playing; ppq = rnd() * 64; }
        if (rnd() < 0.01f) bpm = 30 + rnd() * 300;
        int slot = int(rnd() * 8), note = int(rnd() * 127);
        if (rnd() < 0.5f) {
            if (held[slot]) block(n, {E::noteOff(0, held[slot])});
            else block(n, {E::noteOn(0, note, 1 + int(rnd() * 126), int(rnd() * n)), E::cc(0, 1, int(rnd() * 127)), E::cc(0, 64, rnd() < 0.3f ? 127 : 0)});
            held[slot] = held[slot] ? 0 : note;
        } else block(n);
        s += n;
    }
    std::printf("stress: 20 s of random everything at %.0f Hz passed\n", sr);
}
static void speed() {
    struct Case { const char* what; int swarm; bool all; };
    for (const Case& c : {Case{"one box, the first program", 0, false}, Case{"three boxes", 2, false}, Case{"three boxes, everything on", 2, true}}) {
        fresh(0); setp(kswarm, float(c.swarm));
        if (c.all) { setp(kcrossa, 50); setp(kcrossb, 50); setp(kratea, 3000); setp(krateb, 4000); setp(kpluck, 50); setp(ksub, 50); setp(ksmooth, 300); setp(kmix, 50); setp(kchorus, 50); setp(kdrive, 50); }
        block(128, {E::noteOn(0, 60, 100)}); double best = 1e9;
        for (int k = 0; k < 40; k++) { spent = 0; run(0.25); best = std::min(best, spent / 0.25); }
        std::printf("speed: %s: %.2f %% of one core of this computer\n", c.what, 100 * best);
    }
}
int main(int argc, char** argv) {
    const std::string part = argc > 1 ? argv[1] : "";
    const bool wavs = argc > 2 && !std::strcmp(argv[2], "--wav");
    plugin = new Blurtz();
    if (part == "peaks") peaks(); else if (part == "rates") rates(); else if (part == "clocks") clocks(); else if (part == "memory") memory();
    else if (part == "scales") scales(); else if (part == "keys") keys(); else if (part == "display") display(); else if (part == "mutate") mutate();
    else if (part == "pops") pops(); else if (part == "speed") speed();
    else if (part.rfind("bank", 0) == 0) programs(part[4] - '0', wavs);
    else if (part.rfind("stress", 0) == 0) stress(std::atof(part.c_str() + 6));
    else { std::fprintf(stderr, "which part?\n"); return 2; }
    std::printf("ok %s\n", part.c_str());
    return 0;
}
