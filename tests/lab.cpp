// Renders single settings to WAV for listening and measuring.  build/lab < jobs.txt
// One job a line:  out.wav seconds program notes(60+64|-) held(seconds) id=value id=value ...
#define GC_PLUGIN_ENTRY(X)
#include "../src/Blurtz.cpp"
#include <chrono>
#include <iostream>
#include <sstream>
int main() {
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream in(line);
        std::string path, prog, notes, kv; double secs, held;
        if (!(in >> path >> secs >> prog >> notes >> held)) continue;
        Blurtz* p = new Blurtz();
        p->prepare(44100, 128);
        for (char& c : prog) if (c == '_') c = ' ';
        int pi = -1;
        for (int i = 0; i < p->numPrograms(); i++) if (prog == p->programName(i)) pi = i;
        if (pi < 0) { std::fprintf(stderr, "no program %s\n", prog.c_str()); return 1; }
        p->setProgram(pi); p->reset();
        while (in >> kv) {
            auto e = kv.find('=');
            bool ok = false;
            for (int j = 0; j < Count; j++) if (kv.substr(0, e) == descriptor(j).id) { p->set(j, float(std::atof(kv.c_str() + e + 1))); ok = true; }
            if (!ok) { std::fprintf(stderr, "no parameter %s\n", kv.c_str()); return 1; }
        }
        std::vector<mpc::MidiEvent> on, off;
        if (notes != "-") { std::istringstream ns(notes); std::string n; while (std::getline(ns, n, '+')) { on.push_back(mpc::MidiEvent::noteOn(0, std::atoi(n.c_str()), 100)); off.push_back(mpc::MidiEvent::noteOff(0, std::atoi(n.c_str()))); } }
        float L[128], R[128], *out[] = {L, R};
        std::vector<float> tape;
        const int blocks = int(secs * 44100 / 128), rel = int(held * 44100 / 128);
        auto t0 = std::chrono::steady_clock::now();
        for (int b = 0; b < blocks; b++) {
            mpc::ProcessContext c;
            c.outputs = out; c.numOutputs = 2; c.numFrames = 128; c.sampleRate = 44100;
            c.transport.valid = c.transport.tempoValid = true; c.transport.bpm = 100;
            auto& ev = b == 0 ? on : off;
            if (b == 0 || b == rel) { c.midi = ev.data(); c.numMidiEvents = int(ev.size()); }
            p->process(c);
            for (int i = 0; i < 128; i++) { tape.push_back(L[i]); tape.push_back(R[i]); }
        }
        double el = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
        FILE* f = std::fopen(path.c_str(), "wb");
        if (!f) return 1;
        std::fwrite(tape.data(), 4, tape.size(), f); std::fclose(f);
        std::printf("%s\t%.2f%%\t%ld\t%ld\n", path.c_str(), 100 * el / secs, p->look(0).stepsA, p->look(0).stepsB);
        delete p;
    }
}
