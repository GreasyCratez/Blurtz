// GreasyCratez Blurtz: a chaos synthesizer, after the idea of a small box that plays itself.
//
// Signal flow (the box itself is described at the top of src/bl_engine.h):
//   two triangle oscillators A and B, each stepping a shift register that takes in the other's square wave
//   -> stepped voltages (the rungs) and a sample and hold, bending both oscillators and both peaks
//   -> "is A above B?" = a pulse wave of ever-changing widths, mixed with Source 2
//   -> two resonant peaks, one subtracted from the other -> pluck gate -> loudness envelope (+ a sub)
//   -> up to three boxes side by side (Swarm) -> leash (a limiter) -> width, drive, low / high -> chorus -> echo in
//      time with the MPC -> reverb -> volume -> soft clip -> out.
//
// Keys: a key opens the box and moves its rates and peaks (Track). With Swarm at Two or Three the boxes share out the
//   held keys. Play can also latch, follow the MPC's transport, or leave the box running for good.
//
// Parameters (the list, order and ids live in tools/panel.py, which writes src/bl_params.h; never reorder them):
//   0 Volume (the MPC nudges parameter 0 on every load, so it is the harmless one), then BOX, BRAIN, PEAKS, PLAY, FX,
//   then the touch pad (springs back to 0), Mutate and Back (one-shot keys: they go back to 0 by themselves), and last
//   eight display parameters for the creature: worked out on the audio thread, reported at most 6 at a time, 15 times a
//   second, only when a picture really changes, never in the first two seconds after a load.
#include "bl_engine.h"
#include "bl_bank.h"
#include "gc_preset_report.h"
#include <atomic>
#include <cstdio>

using namespace bl;

class Blurtz : public mpc::Plugin {
    Ctl ctl;
    Box box[MAXBOX];
    Hands hands[MAXBOX];
    Down down;
    Leash leash;
    Fx fx;
    Grid gridA, gridB, gridH;
    float sr = 0, volume = 0;
    std::atomic<bool> clear{true};
    float aim[4]{};                                        // the four big knobs, smoothed
    bool aimed = false;
    // keys
    struct Key { int note, ch; float vel; };
    Key held[16]{}; int heldN = 0;
    Key latched{-1, 0, 1}, last{60, 0, 0.8f};
    float bend = 0, wheel = 0, pressure = 0; bool pedal = false, pedalHeld = false;
    int playMode = 0, boxes = 1; bool transport = false;
    // tempo
    double beats = 0, expect = -1; bool following = false; float bpm = 120;
    // mutate and back, and what the host still has to hear about
    float before[Count]{}; bool haveBefore = false, dirty[Count]{}, keyWas[2]{}; int dirtyN = 0, dirtyAt = 0;
    Rng dice;
    // live display
    static constexpr int kPerTick = 6;
    int shown[kLive]{}, liveClock = 0, liveQuiet = 0, liveNext = 0;
    float armPos[3]{}, mouth = 0;

    static mpc::PluginInfo infoForHost() {
        mpc::PluginInfo i;
        i.name = "Blurtz";
        i.vendor = "GreasyCratez";
        i.isInstrument = true;
        i.uniqueId = MPC_FOURCC('B', 'l', 'r', 'z');
        i.version = 1000; // 0.1.0
        i.numInputs = 0;
        i.numOutputs = 2;
        i.tailSamples = 441000;
        return i;
    }
    void bank() {
        Patch start{};
        for (int j = 0; j < Count; j++) {
            auto d = descriptor(j);
            if (j >= kSound || j == kmutate || j == kundo) d.automatable = false;
            addParam(d);
            start[j] = d.def;
        }
        for (const auto& program : factoryBank) {
            Patch p = start;
            for (int j = 0; j < program.count; j++) p[program.values[j].id] = program.values[j].value;
            addProgram(program.name, std::vector<float>(p.begin(), p.end()));
        }
    }
    static int pick(float x, int n) { return std::min(n - 1, std::max(0, int(x + 0.5f))); }
    static float depth(float pc, float semis) { float x = pc * 0.01f; return semis * x * std::fabs(x); }    // fine near 0
    static float perSample(float ms, float rate) { return 1.0f - std::exp(-1.0f / (rate * 0.001f * std::max(0.02f, ms))); }

    // ---- parameters -> engine settings, once a block -------------------------------------------------------------
    void derive(const Patch& p, const mpc::ProcessContext& ctx) {
        Ctl& c = ctl;
        c.sr = sr; c.fs = sr * OS;
        bpm = float(ctx.transport.bpm);
        if (!ctx.transport.tempoValid || !(bpm >= 20 && bpm <= 400)) bpm = 120;
        c.rungA = depth(p[krunga], 48); c.rungB = depth(p[krungb], 48);
        c.holdA = depth(p[kholda], 48); c.holdB = depth(p[kholdb], 48);
        c.rung1 = depth(p[krung1], 48); c.rung2 = depth(p[krung2], 48); c.spread = depth(p[kspread], 48);
        c.crossA = depth(p[kcrossa], 4); c.crossB = depth(p[kcrossb], 4);
        c.q = 0.62f * std::pow(620.0f, p[kreso] * 0.01f);
        c.mix = p[kmix] * 0.01f; c.loop = p[kloop] * 0.01f;
        static const float units[] = {0, 0.25f, 0.5f, 1, 2, 3, 4, 6, 8};       // steps in a quarter note
        c.unitA = units[pick(p[kclocka], 9)]; c.unitB = units[pick(p[kclockb], 9)];
        int hc = pick(p[kclockh], 11);
        c.holdBy = std::min(hc, 3); c.unitH = hc > 2 ? units[hc - 2] : 0;
        c.swing = p[kswing] * 0.0066f;
        const int len = std::min(16, std::max(3, int(p[klength] + 0.5f)));
        const int st = pick(p[ksteps], 3);
        c.length = len; c.steps = st;
        c.twist = p[ktwist] >= 0.5f; c.holdSrc = pick(p[kholdsrc], 3);
        c.scale.set(pick(p[kscale], 13), pick(p[kroot], 12));
        int to = pick(p[kscaleto], 3);
        c.snapRates = c.scale.on && to != 2; c.snapPeaks = c.scale.on && to != 1;
        c.slew = perSample(0.05f + 0.35f * p[ksmooth], c.fs);
        c.drift = p[kdrift] * 0.02f; c.seed = int(p[kseed] + 0.5f); c.restart = p[krestart] >= 0.5f;
        c.mode = pick(p[kmode], 3);
        float bal = p[kbalance] * 0.01f;
        c.gain1 = std::min(1.0f, 1 - bal); c.gain2 = std::min(1.0f, 1 + bal);
        c.grit = 0.5f * p[kgrit] * p[kgrit] * 0.0001f;
        float bite = p[kbite] * 0.01f;
        c.bite = 0.5f + 5.0f * bite * bite;
        c.src2 = pick(p[ksrc2], 6); c.bias = p[kbias] * 0.018f; c.edge = p[kedge] * 0.01f; c.howl = p[khowl] * 0.016f;
        c.pluck = p[kpluck] * 0.01f; c.pluckDec = perSample(0.35f * p[kpdecay], c.fs);
        c.pfrom = pick(p[kpfrom], 6); c.ptone = p[kptone] * 0.01f;
        c.sub = p[ksub] * p[ksub] * 0.00003f; c.subFrom = pick(p[ksubfrom], 5);
        c.subShape = p[ksubshape] * 0.01f; c.subGate = p[ksubgate] * 0.01f;
        c.atk = perSample(0.35f * p[kattack], sr); c.rel = perSample(0.35f * p[krelease], sr);
        c.vel = p[kvelocity] * 0.01f;
        c.trackRate = p[ktrackrate] * 0.01f; c.trackPeak = p[ktrackpeak] * 0.01f;
        c.glide = p[kglide] > 0 ? 1.0f - std::exp(-float(TICK) / (sr * 0.00035f * p[kglide])) : 1.0f;
        c.differ = p[kdiffer] * 0.01f; c.width = p[kwidth] * 0.01f;
        playMode = pick(p[kplay], 4); boxes = pick(p[kswarm], 3) + 1;
        const float chaos = clampf(p[kchaos] * 0.01f + 1.5f * wheel * p[kwheel] * 0.01f, 0.0f, 3.0f);
        for (int i = 0; i < MAXBOX; i++) {
            Hands& h = hands[i];
            h.bend = bend * std::floor(p[kbend] + 0.5f) + p[ktune];
            h.chaos = chaos;
            h.pokeRate = p[kpokex] * p[khandrate] * 0.0048f;
            h.pokePeak = p[kpokey] * p[khandpeak] * 0.0048f + pressure * p[kpress] * 0.36f;
            // the second and third box lean a little away from the first: other rates, other peaks
            static const float lean[MAXBOX][4] = {{0, 0, 0, 0}, {7.3f, -5.1f, 5.0f, 7.0f}, {-6.2f, 8.4f, -7.0f, 3.0f}};
            for (int k = 0; k < 4; k++) box[i].off[k] = c.differ * lean[i][k];
        }
    }
    Fx::Set effects(const Patch& p) const {
        Fx::Set s;
        static const float len[] = {0.25f, 1.0f / 3, 0.5f, 0.75f, 1.0f, 1.5f, 2.0f};
        s.drive = p[kdrive] * 0.01f;
        s.chorus = p[kchorus] * 0.01f; s.chRate = p[kchrate]; s.chDepth = p[kchdepth] * 0.01f;
        s.width = p[ksidew] * 0.01f;
        s.dMix = p[kdmix] * 0.01f;
        s.dSamples = clampf(len[pick(p[kdtime], 7)] * 60.0f / bpm * sr, 64.0f, Fx::kDl - 4.0f);
        s.dFb = p[kdfb] * 0.01f; s.dTone = p[kdtone] * 0.01f;
        s.rMix = p[krmix] * 0.009f; s.rSize = p[krsize] * 0.01f; s.rDamp = p[krdamp] * 0.01f; s.rMod = p[krmod] * 0.01f;
        s.low = std::pow(10.0f, p[klow] / 20.0f) - 1.0f; s.high = std::pow(10.0f, p[khigh] / 20.0f) - 1.0f;
        s.volume = std::pow(10.0f, p[kvolume] / 20.0f);
        return s;
    }

    // ---- tempo ------------------------------------------------------------------------------------------------------
    void follow(const mpc::ProcessContext& ctx) {
        const auto& t = ctx.transport;
        const bool playing = t.valid && t.playing;
        if (playing && !transport && playMode == 2) begin();                   // the MPC starts: so does the phrase
        transport = playing;
        if (!playing || !t.ppqValid || !(t.ppqPos > -1e6 && t.ppqPos < 1e9)) { following = false; return; }
        if (!following || std::fabs(t.ppqPos - expect) > 0.25) lineUp(t.ppqPos);
        following = true;
        beats = t.ppqPos;
    }
    void lineUp(double at) {                                                   // the grids start counting from here
        beats = at;
        for (Grid* g : {&gridA, &gridB, &gridH}) g->lastUnit = -1;
    }

    // ---- keys -------------------------------------------------------------------------------------------------------
    void begin() {                                                             // a new phrase
        if (ctl.restart)
            for (auto& b : box) b.restart(ctl);
        if (ctl.restart && !following) lineUp(0);
        for (auto& b : box) b.strike(ctl);
    }
    void assign() {                                                            // which box answers to which key
        Key list[16]; int n = 0;
        if (playMode == 1) { if (latched.note >= 0) list[n++] = latched; }
        else for (int i = heldN - 1; i >= 0; i--) list[n++] = held[i];         // newest first
        const bool keys = n > 0 || pedalHeld;
        const bool run = keys || playMode == 3 || (playMode == 2 && transport);
        for (int i = 0; i < MAXBOX; i++) {
            Box& b = box[i];
            const Key k = n ? list[i % n] : last;
            const bool was = b.awake();
            b.open = run && i < boxes;
            b.pitchTo = float(k.note - 60);
            if (b.open) { b.vel = k.vel; if (!was) { b.pitch = b.pitchTo; b.p1.clear(); b.p2.clear(); } }
        }
    }
    void noteOn(int ch, int n, float v) {
        const Key k{n, ch, v};
        last = k;
        if (playMode == 1) {
            if (latched.note == n) { latched.note = -1; assign(); return; }     // the same key again: off
            latched = k;
        }
        for (int i = 0; i < heldN; i++)
            if (held[i].note == n && held[i].ch == ch) { for (int j = i; j + 1 < heldN; j++) held[j] = held[j + 1]; heldN--; break; }
        if (heldN == 16) { for (int j = 0; j < 15; j++) held[j] = held[j + 1]; heldN--; }
        held[heldN++] = k;
        assign();
        begin();
    }
    void noteOff(int ch, int n) {
        for (int i = 0; i < heldN; i++)
            if (held[i].note == n && held[i].ch == ch) {
                last = held[i];
                for (int j = i; j + 1 < heldN; j++) held[j] = held[j + 1];
                heldN--;
                if (heldN == 0 && pedal) pedalHeld = true;
                break;
            }
        assign();
    }
    void quiet() { heldN = 0; pedalHeld = false; latched.note = -1; assign(); }
    void midi(const mpc::MidiEvent& e) {
        if (e.isNoteOn()) { noteOn(e.channel(), e.note(), e.velocity() / 127.0f); return; }
        if (e.isNoteOff()) { noteOff(e.channel(), e.note()); return; }
        if (e.isPitchBend()) bend = e.pitchBend() / 8192.0f;
        if (e.isAftertouch()) pressure = e.data[1] / 127.0f;
        if (e.isController()) {
            const int cc = e.controller();
            const float x = e.controllerValue() / 127.0f;
            if (cc == 1) wheel = x;
            if (cc == 64) { pedal = x >= 0.5f; if (!pedal && pedalHeld) { pedalHeld = false; assign(); } }
            if (cc == 121) { bend = wheel = pressure = 0; pedal = pedalHeld = false; assign(); }
            if (cc == 123 || cc == 120) { quiet(); if (cc == 120) for (auto& b : box) b.clear(); }
        }
    }

    // ---- Mutate and Back ----------------------------------------------------------------------------------------------
    void put(int j, float v) {
        const mpc::Param& d = param(j);
        v = clampf(v, d.min, d.max);
        if (get(j) == v) return;
        set(j, v);
        tell(j);
    }
    void tell(int j) { if (!dirty[j]) { dirty[j] = true; dirtyN++; } }
    static bool mutable_(int j) { return (j >= kratea && j < kloop) || j == kseed; }
    void mutate() {                                        // about half of the box's knobs move, most of them a little
        for (int j = 0; j < kKnobs; j++) before[j] = get(j);
        haveBefore = true;
        for (int j = kratea; j < kloop; j++) {
            if (dice.uni() > 0.5f) continue;
            const bool leap = dice.uni() < 0.2f;
            const float now = get(j);
            switch (j) {
            case kratea: case krateb: put(j, now * exp2f_(dice.bi() * (leap ? 3.0f : 0.8f))); break;
            case kpeak1: case kpeak2: put(j, clampf(now * exp2f_(dice.bi() * (leap ? 2.0f : 0.7f)), 70.0f, 6000.0f)); break;
            case kreso: put(j, clampf(now + dice.bi() * (leap ? 25.0f : 8.0f), 45.0f, 97.0f)); break;
            case kmix: if (leap) put(j, 100.0f - 60.0f * dice.uni()); break;
            case kcrossa: case kcrossb: put(j, leap ? 90.0f * dice.uni() * dice.uni() : now * (0.7f + 0.6f * dice.uni())); break;
            default: put(j, clampf(now + dice.bi() * (leap ? 90.0f : 25.0f), -95.0f, 95.0f)); break;
            }
        }
        put(kseed, float(1 + int(dice.uni() * 98.99f)));
    }
    void undo() {                                          // and again brings the mutation back
        if (!haveBefore) return;
        for (int j = 0; j < kKnobs; j++) {
            if (!mutable_(j)) continue;
            const float now = get(j);
            put(j, before[j]);
            before[j] = now;
        }
    }
    void keysPressed() {
        for (int i = 0; i < 2; i++) {
            const int j = i ? kundo : kmutate;
            const bool on = get(j) >= 0.5f;
            if (liveQuiet > 0) { keyWas[i] = on; continue; }                    // a project that was saved with a key down
            if (on && !keyWas[i]) { if (i) undo(); else mutate(); }
            keyWas[i] = false;
            if (on) { set(j, 0); tell(j); }
        }
    }
    void report() {
        for (int sent = 0, i = 0; dirtyN > 0 && i < Count && sent < 8; i++) {
            const int j = dirtyAt;
            dirtyAt = (dirtyAt + 1) % Count;
            if (!dirty[j]) continue;
            dirty[j] = false; dirtyN--; sent++;
            notifyHostParameterChanged(j);
        }
    }

    // ---- the creature: audio thread, once a block, bounded -----------------------------------------------------------
    void show(int frames, float peak) {
        const Box& b = box[0];
        const float k = std::min(1.0f, frames / (0.045f * sr));
        const float to[3] = {b.tA, b.tB, b.hold};
        for (int i = 0; i < 3; i++) armPos[i] += k * ((b.awake() ? to[i] : 0.0f) - armPos[i]);
        mouth = std::max(peak, mouth - mouth * std::min(1.0f, frames / (0.09f * sr)));
        if (liveQuiet > 0) { liveQuiet -= frames; return; }
        if ((liveClock -= frames) > 0) return;
        liveClock = int(sr / 15);
        int want[kLive]; static const int top[kLive] = {kBitF - 1, kBitF - 1, kEyeF - 1, kEyeF - 1, kMouthF - 1, kArmF - 1, kArmF - 1, kArmF - 1};
        want[0] = int(b.regA & 15); want[1] = int(b.regB & 15);
        for (int i = 0; i < 2; i++)                        // 0 = asleep, then the peak from 40 Hz up to 8 kHz
            want[2 + i] = b.awake() ? 1 + int(sat(((i ? b.s2 : b.s1) - 28.0f) / 92.0f) * (kEyeF - 2) + 0.5f) : 0;
        want[4] = int(sat(std::sqrt(mouth) * 1.15f) * (kMouthF - 1) + 0.5f);
        for (int i = 0; i < 3; i++) want[5 + i] = int(sat(0.5f + 0.5f * armPos[i]) * (kArmF - 1) + 0.5f);
        for (int n = 0, sent = 0; n < kLive && sent < kPerTick; n++) {
            const int j = (liveNext + n) % kLive;
            if (want[j] == shown[j]) continue;
            shown[j] = want[j];
            set(kbitsa + j, want[j] / float(top[j]));
            notifyHostParameterChanged(kbitsa + j);
            if (++sent == kPerTick) liveNext = (j + 1) % kLive;
        }
    }

  public:
    Blurtz() : mpc::Plugin(infoForHost()) {
        for (int i = 0; i < MAXBOX; i++) box[i].index = i;
        bank();
        dice.seed(20261225);
        std::fill(shown, shown + kLive, -1);
    }
    const Box& look(int i) const { return box[i]; }        // for the tests
    bool formatValue(int index, float value, std::string& out) override {
        if (index >= kpokex) { out.clear(); return true; }                     // pictures and keys: no text
        const mpc::Param& d = param(index);            // the text carries the unit
        const double v = double(value);
        const std::string u = unitOf(index);                // short: no allocation
        char b[24];
        if (u == "Hz") std::snprintf(b, sizeof b, v < 9.995 ? "%.2f Hz" : v < 99.95 ? "%.1f Hz" : v < 999.5 ? "%.0f Hz" : "%.2f kHz", v < 999.5 ? v : v * 0.001);
        else if (u == "ms") std::snprintf(b, sizeof b, v < 999.5 ? "%.0f ms" : "%.2f s", v < 999.5 ? v : v * 0.001);
        else if (u == "%") std::snprintf(b, sizeof b, d.min < 0 && std::fabs(v) >= 0.5 ? "%+.0f %%" : "%.0f %%", std::round(v) + 0.0);
        else if (u == "dB") std::snprintf(b, sizeof b, "%.1f dB", v);
        else if (u == "st") std::snprintf(b, sizeof b, index == kbend ? "%.0f st" : std::fabs(v) < 0.05 ? "%.1f st" : "%+.1f st", index != kbend && std::fabs(v) < 0.05 ? 0.0 : v);
        else return false;
        out = b;
        return true;
    }
    void prepare(double, int) override { reset(); }
    void reset() override { clear.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override {
        if (ctx.numOutputs < 1) return;
        const float rate = ctx.sampleRate >= 16000 && ctx.sampleRate <= 192000 ? float(ctx.sampleRate) : 44100;
        const bool fresh = clear.exchange(false, std::memory_order_acq_rel) || sr != rate;
        if (fresh) {
            sr = rate;
            fx.sr = sr; fx.clear(); down.clear(); leash = Leash{};
            for (auto& b : box) b.clear();
            heldN = 0; latched.note = -1; last = Key{60, 0, 0.8f};
            bend = wheel = pressure = 0; pedal = pedalHeld = false; transport = false; following = false;
            lineUp(0); volume = 0; aimed = false;
            std::fill(shown, shown + kLive, -1);
            std::fill(armPos, armPos + 3, 0.0f); mouth = 0;
            liveQuiet = int(2 * sr);
        }
        keysPressed();
        Patch p;
        for (int j = 0; j < Count; j++) {
            const float x = get(j);
            p[j] = std::isfinite(x) ? x : param(j).def;
        }
        derive(p, ctx);
        if (fresh) for (auto& b : box) b.restart(ctl);
        follow(ctx);
        assign();
        const float want[4] = {hzToSemi(p[kratea]), hzToSemi(p[krateb]), hzToSemi(p[kpeak1]), hzToSemi(p[kpeak2])};
        if (!aimed) { std::copy(want, want + 4, aim); aimed = true; }
        Fx::Set set = effects(p);
        const float volumeTo = set.volume;
        if (volume <= 0) volume = volumeTo;
        const float knob = std::min(1.0f, TICK / (0.012f * sr)), per = bpm / (60.0f * sr);
        static const float gain[MAXBOX] = {1.0f, 0.75f, 0.62f};
        static const float pan[3][3] = {{0, 0, 0}, {-0.6f, 0.6f, 0}, {-0.75f, 0.75f, 0}};
        const int count = boxes;
        float peak = 0;
        int event = 0, done = 0;
        while (done < ctx.numFrames) {
            while (event < ctx.numMidiEvents && ctx.midi[event].sampleOffset <= done) midi(ctx.midi[event++]);
            int n = std::min(TICK, ctx.numFrames - done);
            if (event < ctx.numMidiEvents) n = std::min(n, std::max(1, ctx.midi[event].sampleOffset - done));
            for (int i = 0; i < 4; i++) aim[i] += (want[i] - aim[i]) * knob;
            ctl.semiA = aim[0]; ctl.semiB = aim[1]; ctl.semi1 = aim[2]; ctl.semi2 = aim[3];
            gridA.unit = ctl.unitA; gridB.unit = ctl.unitB; gridH.unit = ctl.unitH;
            const int ga = gridA.find(beats, per, n, ctl.swing), gb = gridB.find(beats, per, n, ctl.swing),
                      gh = gridH.find(beats, per, n, ctl.swing);
            float hl[TICK * OS], hr[TICK * OS], l[TICK], r[TICK];
            std::memset(hl, 0, sizeof hl); std::memset(hr, 0, sizeof hr);
            for (int i = 0; i < MAXBOX; i++) {
                Box& b = box[i];
                b.tick(ctl, hands[i], n);
                if (!b.awake()) continue;
                const float at = pan[count - 1][i];
                b.render(ctl, hands[i], hl, hr, n, ga, gb, gh, gain[count - 1] * std::min(1.0f, 1 - at), gain[count - 1] * std::min(1.0f, 1 + at));
            }
            down.run(hl, hr, l, r, n);
            for (int i = 0; i < n; i++) { l[i] *= kMaster; r[i] *= kMaster; }
            leash.run(l, r, n, sr);
            for (int i = 0; i < n; i++) peak = std::max(peak, std::max(std::fabs(l[i]), std::fabs(r[i])));
            volume += (volumeTo - volume) * std::min(1.0f, n / (0.01f * sr));
            set.volume = volume;
            fx.process(l, r, n, set);
            for (int i = 0; i < n; i++) {
                ctx.outputs[0][done + i] = l[i];
                if (ctx.numOutputs > 1) ctx.outputs[1][done + i] = r[i];
            }
            beats += double(n) * per;
            done += n;
        }
        expect = beats;
        while (event < ctx.numMidiEvents) midi(ctx.midi[event++]);
        report();
        show(ctx.numFrames, peak);
    }
    static constexpr float kMaster = 2.6f;
};
GC_PLUGIN_ENTRY(Blurtz)
