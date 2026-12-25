// Written by tools/panel.py: do not edit. The order and the ids are permanent.
#pragma once
#include "mpc_plugin.h"
namespace bl {
enum Param { kvolume, kratea, krunga, kholda, kcrossa, krateb, krungb, kholdb, kcrossb, kpeak1, krung1, kspread, kreso, kpeak2, krung2, kmix, kloop, kclocka, kclockb, kclockh, kswing, klength, ksteps, ktwist, kholdsrc, kscale, kroot, kscaleto, ksmooth, kseed, krestart, kchaos, kdrift, kmode, kbalance, kgrit, kbite, ksrc2, kbias, kedge, khowl, kpluck, kpdecay, kpfrom, kptone, ksub, ksubfrom, ksubshape, ksubgate, kplay, kattack, krelease, kvelocity, ktrackrate, ktrackpeak, kglide, kbend, khandrate, khandpeak, kwheel, kpress, kswarm, kdiffer, kwidth, ktune, kchorus, kchrate, kchdepth, kdrive, kdmix, kdtime, kdfb, kdtone, krmix, krsize, krdamp, krmod, klow, khigh, ksidew, kpokex, kpokey, kmutate, kundo, kbitsa, kbitsb, keye1, keye2, kmouth, karma, karmb, karmh, Count };
constexpr int kKnobs = kpokex, kSound = kbitsa, kLive = 8, kBitF = 16, kEyeF = 24, kMouthF = 10, kArmF = 16;
inline mpc::Param descriptor(int i) {
    switch (i) {
    case 0: return mpc::floatParam("volume","Volume",-40,6,-6,"",1);
    case 1: return mpc::logParam("ratea","Rate A",0.02,8000,3.2,"",2);
    case 2: return mpc::floatParam("runga","Rung to A",-100,100,45,"",0);
    case 3: return mpc::floatParam("holda","Hold to A",-100,100,20,"",0);
    case 4: return mpc::floatParam("crossa","B to A",0,100,0,"",0);
    case 5: return mpc::logParam("rateb","Rate B",0.02,8000,7.5,"",2);
    case 6: return mpc::floatParam("rungb","Rung to B",-100,100,45,"",0);
    case 7: return mpc::floatParam("holdb","Hold to B",-100,100,0,"",0);
    case 8: return mpc::floatParam("crossb","A to B",0,100,0,"",0);
    case 9: return mpc::logParam("peak1","Peak 1",20,12000,320,"",0);
    case 10: return mpc::floatParam("rung1","Rung to Peak 1",-100,100,60,"",0);
    case 11: return mpc::floatParam("spread","Hold to Peaks",-100,100,35,"",0);
    case 12: return mpc::floatParam("reso","Resonance",0,100,72,"",0);
    case 13: return mpc::logParam("peak2","Peak 2",20,12000,900,"",0);
    case 14: return mpc::floatParam("rung2","Rung to Peak 2",-100,100,60,"",0);
    case 15: return mpc::floatParam("mix","Source Mix",0,100,100,"",0);
    case 16: return mpc::floatParam("loop","Loop",0,100,0,"",0);
    case 17: return mpc::choiceParam("clocka","Clock A",{"Wild","1 Bar","1/2","1/4","1/8","1/8 T","1/16","1/16 T","1/32"},0);
    case 18: return mpc::choiceParam("clockb","Clock B",{"Wild","1 Bar","1/2","1/4","1/8","1/8 T","1/16","1/16 T","1/32"},0);
    case 19: return mpc::choiceParam("clockh","Hold Clock",{"Wild","Step A","Step B","1 Bar","1/2","1/4","1/8","1/8 T","1/16","1/16 T","1/32"},0);
    case 20: return mpc::floatParam("swing","Swing",0,100,0,"",0);
    case 21: return mpc::intParam("length","Length",3,16,4,"");
    case 22: return mpc::choiceParam("steps","Steps",{"Leaping","Falling","Wide"},0);
    case 23: return mpc::choiceParam("twist","Twist",{"Off","On"},1);
    case 24: return mpc::choiceParam("holdsrc","Hold Source",{"Rungs","Wave B","Noise"},0);
    case 25: return mpc::choiceParam("scale","Scale",{"Off","Chromatic","Major","Minor","Dorian","Phrygian","Harm Min","Maj Pent","Min Pent","Blues","Whole","Fifths","Octaves"},0);
    case 26: return mpc::choiceParam("root","Root",{"C","C#","D","D#","E","F","F#","G","G#","A","A#","B"},0);
    case 27: return mpc::choiceParam("scaleto","Scale To",{"Both","Rates","Peaks"},0);
    case 28: return mpc::floatParam("smooth","Smooth",0,500,0,"",0);
    case 29: return mpc::intParam("seed","Seed",1,99,1,"");
    case 30: return mpc::choiceParam("restart","Restart",{"Free","Key"},0);
    case 31: return mpc::floatParam("chaos","Chaos",0,200,100,"",0);
    case 32: return mpc::floatParam("drift","Drift",0,100,15,"",0);
    case 33: return mpc::choiceParam("mode","Mode",{"Twin","Sum","Chain"},0);
    case 34: return mpc::floatParam("balance","Balance",-100,100,0,"",0);
    case 35: return mpc::floatParam("grit","Grit",0,100,15,"",0);
    case 36: return mpc::floatParam("bite","Bite",0,100,20,"",0);
    case 37: return mpc::choiceParam("src2","Source 2",{"Noise","Wave A","Wave B","A x B","Rungs","Crackle"},0);
    case 38: return mpc::floatParam("bias","Bias",-100,100,0,"",0);
    case 39: return mpc::floatParam("edge","Edge",0,100,0,"",0);
    case 40: return mpc::floatParam("howl","Howl",0,100,0,"",0);
    case 41: return mpc::floatParam("pluck","Pluck",0,100,0,"",0);
    case 42: return mpc::logParam("pdecay","Pluck Decay",10,4000,220,"",0);
    case 43: return mpc::choiceParam("pfrom","Pluck From",{"Step A","Step B","Hold","Bit A","Bit B","Bits A+B"},0);
    case 44: return mpc::floatParam("ptone","Pluck Tone",0,100,50,"",0);
    case 45: return mpc::floatParam("sub","Sub",0,100,0,"",0);
    case 46: return mpc::choiceParam("subfrom","Sub From",{"Rate A","Rate B","Peak 1","Peak 2","Key"},2);
    case 47: return mpc::floatParam("subshape","Sub Shape",0,100,20,"",0);
    case 48: return mpc::floatParam("subgate","Sub Pluck",0,100,100,"",0);
    case 49: return mpc::choiceParam("play","Play",{"Keys","Latch","MPC Play","Always"},0);
    case 50: return mpc::logParam("attack","Attack",1,8000,4,"",0);
    case 51: return mpc::logParam("release","Release",5,12000,300,"",0);
    case 52: return mpc::floatParam("velocity","Velocity",0,100,40,"",0);
    case 53: return mpc::floatParam("trackrate","Track Rates",0,100,100,"",0);
    case 54: return mpc::floatParam("trackpeak","Track Peaks",0,100,100,"",0);
    case 55: return mpc::floatParam("glide","Glide",0,2000,0,"",0);
    case 56: return mpc::intParam("bend","Bend",1,24,12,"");
    case 57: return mpc::floatParam("handrate","Poke Rates",-100,100,50,"",0);
    case 58: return mpc::floatParam("handpeak","Poke Peaks",-100,100,60,"",0);
    case 59: return mpc::floatParam("wheel","Wheel Chaos",0,100,60,"",0);
    case 60: return mpc::floatParam("press","Press Peaks",-100,100,30,"",0);
    case 61: return mpc::choiceParam("swarm","Swarm",{"One","Two","Three"},0);
    case 62: return mpc::floatParam("differ","Differ",0,100,30,"",0);
    case 63: return mpc::floatParam("width","Width",0,100,60,"",0);
    case 64: return mpc::floatParam("tune","Tune",-24,24,0,"",1);
    case 65: return mpc::floatParam("chorus","Chorus",0,100,0,"",0);
    case 66: return mpc::logParam("chrate","Chorus Rate",0.05,8,0.5,"",2);
    case 67: return mpc::floatParam("chdepth","Chorus Depth",0,100,50,"",0);
    case 68: return mpc::floatParam("drive","Drive",0,100,0,"",0);
    case 69: return mpc::floatParam("dmix","Echo",0,100,12,"",0);
    case 70: return mpc::choiceParam("dtime","Echo Time",{"1/16","1/8 T","1/8","1/8 D","1/4","1/4 D","1/2"},3);
    case 71: return mpc::floatParam("dfb","Echo Repeat",0,95,40,"",0);
    case 72: return mpc::floatParam("dtone","Echo Tone",0,100,60,"",0);
    case 73: return mpc::floatParam("rmix","Space",0,100,18,"",0);
    case 74: return mpc::floatParam("rsize","Space Size",0,100,55,"",0);
    case 75: return mpc::floatParam("rdamp","Space Damp",0,100,40,"",0);
    case 76: return mpc::floatParam("rmod","Space Mod",0,100,30,"",0);
    case 77: return mpc::floatParam("low","Low",-12,12,0,"",1);
    case 78: return mpc::floatParam("high","High",-12,12,0,"",1);
    case 79: return mpc::floatParam("sidew","Stereo",0,200,100,"",0);
    case 80: return mpc::floatParam("pokex","Poke X",-100,100,0,"",0);
    case 81: return mpc::floatParam("pokey","Poke Y",-100,100,0,"",0);
    case 82: return mpc::choiceParam("mutate","Mutate",{"Off","On"},0);
    case 83: return mpc::choiceParam("undo","Back",{"Off","On"},0);
    case 84: return mpc::floatParam("bitsa","Bits A",0,1,0,"",0);
    case 85: return mpc::floatParam("bitsb","Bits B",0,1,0,"",0);
    case 86: return mpc::floatParam("eye1","Eye 1",0,1,0,"",0);
    case 87: return mpc::floatParam("eye2","Eye 2",0,1,0,"",0);
    case 88: return mpc::floatParam("mouth","Mouth",0,1,0,"",0);
    case 89: return mpc::floatParam("arma","Arm A",0,1,0,"",0);
    case 90: return mpc::floatParam("armb","Arm B",0,1,0,"",0);
    case 91: return mpc::floatParam("armh","Arm H",0,1,0,"",0);
    default: return {};
    }
}
inline const char* unitOf(int i) {          // Blurtz::formatValue writes it into the text
    static const char* const u[Count] = {"dB", "Hz", "%", "%", "%", "Hz", "%", "%", "%", "Hz", "%", "%", "%", "Hz", "%", "%", "%", "", "", "", "%", "", "", "", "", "", "", "", "ms", "", "", "%", "%", "", "%", "%", "%", "", "%", "%", "%", "%", "ms", "", "%", "%", "", "%", "%", "", "ms", "ms", "%", "%", "%", "ms", "st", "%", "%", "%", "%", "", "%", "%", "st", "%", "Hz", "%", "%", "%", "", "%", "%", "%", "%", "%", "%", "dB", "dB", "%", "%", "%", "", "", "", "", "", "", "", "", "", ""};
    return u[i];
}
}
