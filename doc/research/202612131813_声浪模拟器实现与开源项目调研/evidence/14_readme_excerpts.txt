# 开源项目 README 节选（原文，不翻译不改写）
生成: extract_readmes.py。每个仓库一段，文件头记录来源地址、抓取时间与 README 正文的 SHA-256。行号是 README 自身的行号（与 GitHub 文件视图一致）。

==============================================================================
## source: https://raw.githubusercontent.com/ATG-Simulator/VehicleNoiseSynthesizer/main/README.md (HTTP 200, fetched 2026-12-13 18:32:52 +0800)
README 正文 SHA-256: 3bea0802d449479d32457526cc35ea6255edf2ff45e6cdb6da7dc8bc98277fee  字节: 8950
--- README 第 10-10 行 ---
   10	VNS is an open-source, free, multi-threaded async audio add-on primarily designed for Unity to simulate vehicle sounds based on engine RPM, similar to a granulator, and it has no dependencies such as FMOD. Originally designed for [my hobby project](https://atg-simulator.com/). It is best for transmission, exhaust, engine, and intake sounds and is intended for each of those audio sources separately.
--- README 第 52-52 行 ---
   52	ℹ️ Uses real audio clips per Engine RPM and Engine Load to create realistic sound/noise. Two-neighbour constant-power crossfade with cylinder-aware pair hold timing.
--- README 第 58-76 行 ---
   58	✅ Lightweight - async Burst-compiled calculations per fixed delta time (non-WebGL), synchronous fallback for WebGL.
   59	
   60	✅ Uses only Unity, optionally supports Unity Audio Mixer. Full WebGL compatibility.
   61	
   62	✅ Advanced parameters to fine-tune the audio effect - per-clip min/max pitch, volume offset, pitch offset.
   63	
   64	✅ Accurate constant-power crossfade blending between neighbouring RPM clips (cos² + sin² = 1).
   65	
   66	✅ Refreshed custom inspector with active-pair volume envelope visualization and per-clip pitch range readouts.
   67	
   68	✅ Cylinder-aware pair hold timing for realistic combustion-engine character.
   69	
   70	---
   71	
   72	**_Cons:_**
   73	
   74	❌ Needs separate audio files per RPM¹
   75	
   76	❌ Needs careful tweaking and spending time adjusting parameters to properly simulate a realistic vehicle sound with it
--- README 第 92-104 行 ---
   92	⚠️ **_Alternatives?_**
   93	
   94	Although this asset was done with the idea of using it in [my passion project ATG Simulator](https://ATG-Simulator.com), the paid ones might be easier to work with. Below is a list of assets and plugins you can use instead - prices valid at the time of writing:
   95	
   96	- [FMOD Indie _(Free under some limitations, needs your audio clips)_](https://www.fmod.com/download)
   97	- Unity Asset: [**Realistic Engine Sounds** (from 23 US$ to +260 USD with most needed audio clips)](https://assetstore.unity.com/packages/tools/audio/realistic-engine-sounds-2-pro-edition-224783)
   98	- Unity/Unreal/... Plugin: [**Crankcase Rev** (from 1,500 USD)](https://www.audiokinetic.com/en/products/plugins/crankcase-rev/)
   99	- DAW Plugin _(Can mix both engine and exhaust sounds of different vehicles)_: [**Igniter** (430 USD)](https://www.krotosaudio.com/igniter/)
  100	- DAW Plugin _(Recommended for engine sounds only)_: [**Audio Motors**](https://lesound.io/product/audiomotors-pro/)
  101	- Unity Asset: [**Granular Synthesis for Engine Audio** (Free)](https://github.com/CombatWombatZockchster/Granular-Synthesis-for-Engine-Audio)
  102	- Unity/Unreal _(Procedural Engine Sounds)_: [**Nemisindo Engine** (44 USD)](https://assetstore.unity.com/packages/tools/audio/nemisindo-engine-procedural-sound-effects-222246)
  103	- Standalone _(Procedural Realistic Car Sounds, very CPU intensive)_: [**Engine Simulator** (Free)](https://www.engine-sim.parts/)
  104	- Android App _(Limited predefined audio files, basic non-seamless loop)_: [**RevHeadz** (free but w/ in-app purchases)](https://rev-headz.com/)
--- README 第 123-127 行 ---
  123	ℹ️ **_How does it work?_**
  124	
  125	<img src="https://raw.githubusercontent.com/ATG-Simulator/VehicleNoiseSynthesizer/main/Depiction.jpg" alt="How does this asset work, Simplified in an image." width="65%">
  126	
  127	Two neighbouring audio clips (lo / hi) are crossfaded at any given RPM using a constant-power cosine/sine pan law (`cos² + sin² = 1`). The active pair is selected by a hysteresis-buffered nearest-neighbour search with cylinder-aware hold timing. Per-clip pitch follows a continuous RPM-progress mapping. A Burst-compiled job system (non-WebGL) batches all synthesizer instances for maximum performance.
--- README 第 153-155 行 ---
  153	⁰ Transmission and differential sounds from the video are not included in this script. Also, blow-off and other sounds are not part of this asset, as they are not intended to be.
  154	
  155	¹ This script is also inspired by this video of the Turn10 Audio Engineer: <https://youtu.be/UNvka9GL-9k>. Same as Forza Horizon 3 or Forza Motorsport 7, it needs audio clips based on different RPM speeds. _E.g. `Ferrari458Engine_Accelerating_at_the_rpm_speed_of_5000.wav`._ It needs at least one accelerating audio clip; very few or too many clips may result in subpar quality.

==============================================================================
## source: https://raw.githubusercontent.com/Antonio-R1/engine-sound-generator/main/README.md (HTTP 200, fetched 2026-12-13 18:32:50 +0800)
README 正文 SHA-256: 7cd1d8566b3410929bfce622df82ec7b77187295e5015a51b943ff80e5336e8e  字节: 4172
--- README 第 1-7 行 ---
    1	# Engine Sound Generator
    2	an engine sound generator written in JavaScript using the Web Audio API
    3	
    4	Some attempts to implement an engine sound generator based on the ideas from [this paper](https://www.researchgate.net/publication/280086598_Physically_informed_car_engine_sound_synthesis_for_virtual_and_augmented_environments) [[1]](#1)
    5	and by using Three.js and the Web Audio API.
    6	
    7	The Doppler effect is also implemented by using DelayNodes and setting the value of `delayTime`.
--- README 第 18-19 行 ---
   18	The second attempt uses an AudioWorklet for generating the audio. Now, the volume for the intake, engine block vibrations and outlet sound can be set seperately
   19	and also the algorithm for the Doppler effect has been improved compared to the first attempt.
--- README 第 43-74 行 ---
   43	The waveguide lengths are specified in samples.
   44	
   45	```javascript
   46	   soundCarEngine = new EngineSoundGenerator({listener: listener, parameters: {cylinders: 4,
   47	
   48	                                    intakeWaveguideLength: 100,
   49	                                    exhaustWaveguideLength: 100,
   50	                                    extractorWaveguideLength: 100,
   51	
   52	                                    intakeOpenReflectionFactor: 0.01,
   53	                                    intakeClosedReflectionFactor: 0.95,
   54	
   55	                                    exhaustOpenReflectionFactor: 0.01,
   56	                                    exhaustClosedReflectionFactor: 0.95,
   57	                                    ignitionTime: 0.016,
   58	
   59	                                    straightPipeWaveguideLength: 128,
   60	                                    straightPipeReflectionFactor: 0.01,
   61	
   62	                                    mufflerElementsLength: [10, 15, 20, 25],
   63	                                    action: 0.1,
   64	
   65	                                    outletWaveguideLength: 5,
   66	                                    outletReflectionFactor: 0.01}});
   67	```
   68	
   69	The value of the rpm paremeter can be set in the following way:
   70	
   71	```javascript
   72	      let rpmParam = soundCarEngine.worklet.parameters.get('rpm');
   73	      rpmParam.value = someValue;
   74	```
--- README 第 76-82 行 ---
   76	### Wasm version
   77	<http://antonio-r1.github.io/engine-sound-generator/src/engine_sound_generator/sounds_worklet_wasm.htm>
   78	
   79	The second attempt has also been ported to C++ and compiled with Emscripten to WebAssembly for making
   80	the sound generator more efficient and removing the glitches. It can be built by activating the environment
   81	variables of Emscripten and running `make` in the `sound_generator_wasm` folder.
   82	This version can be used like the JavaScript version as described above, only the modules have to be imported from a different file:
--- README 第 88-90 行 ---
   88	## Third party software used / References
   89	- [Three.js](https://github.com/mrdoob/three.js)
   90	- <a id="1">[1]</a>  Baldan, Stefano & Lachambre, Helene & Delle Monache, Stefano & Boussard, Patrick. (2015). Physically informed car engine sound synthesis for virtual and augmented environments. 10.1109/SIVE.2015.7361287.

==============================================================================
## source: https://raw.githubusercontent.com/BeigeMatchbox/mojoEngineSim/master/README.md (HTTP 200, fetched 2026-12-13 18:32:53 +0800)
README 正文 SHA-256: 47c791c4a74d580094113042e1554e8ec94fd79d5554759d757ef950c9c9c287  字节: 1626
--- README 第 5-11 行 ---
    5	This is an Arduino project that uses a looping sample to roughly generate engine sound effects. It's
    6	based on the example at http://playground.arduino.cc/Code/PCMAudio you can still see the remnants
    7	in the timer setup functions.
    8	
    9	It can be configured to be controlled by a pot, or analog voltage. A pulse width as you would get from
   10	a standard RC receiver, or you can talk to it over SPI. You can also connect a MCP4131 for automatic
   11	volume control.
--- README 第 16-16 行 ---
   16	Should work on anything at 16MHz with an ATMega328, and will probably work fine on an ATMega168.

==============================================================================
## source: https://raw.githubusercontent.com/BitResonant/EV-engine-sound-sonification/main/README.md (HTTP 200, fetched 2026-12-13 18:33:03 +0800)
README 正文 SHA-256: 8281bfd7735cfde82bca2ca5baeff24c525c843da41a1b993eb5b54ab757eb8a  字节: 36420
--- README 第 1-9 行 ---
    1	# EV engine sound sonification
    2	
    3	A real-time synthesis engine that turns live vehicle telemetry into an interior engine sound for electric vehicles. A Python bridge reads RPM, engine load and speed from the OBD-II port and streams them over OSC to a hybrid wavetable/granular engine in Max MSP. The system was tested on the road.
    4	
    5	[Matteo Caruso Linardon](https://carusolinardon.com) led the research and DSP development. Road testing was done with Gabriele Piscanec, who provided the test vehicle and drove all recorded sessions.
    6	
    7	Project page: https://carusolinardon.com/ev-engine-sound
    8	
    9	[![License: CC BY-NC-SA 4.0](https://licensebuttons.net/l/by-nc-sa/4.0/88x31.png)](https://creativecommons.org/licenses/by-nc-sa/4.0/)
--- README 第 15-26 行 ---
   15	Across 18 recorded drives, a new telemetry frame arrives every 96 ms, while the DSP needs a value every 1.33 ms. About 72 audio blocks pass between one frame and the next, and occasionally 191. Most of the engineering went into building a continuous, believable control signal from that stream and deciding how the sound behaves when a frame arrives late.
   16	
   17	## At a glance
   18	
   19	- Telemetry arrives every 96 ms and the DSP runs on 1.33 ms blocks. Bridging that [72-block gap](#telemetry-arrives-72-audio-blocks-apart), measured over 22,367 frames, took more work than the synthesis itself.
   20	- The pitch dropouts in the recordings fall on a [128-frame grid](#lost-frames). That pattern separates an acquisition-stack artefact from the gear-change zeros of the test car, which are far more common.
   21	- A fourth OBD-II parameter would cost [16% of the live frame rate](#why-three-parameters). This is why the engine uses three, and why reverse gear has no dedicated sound.
   22	- The granular layer runs 36 voices, [the lowest count that produced the intended texture](#cpu-cost). The count was kept low with constrained hardware in mind; the profiling section describes what has and hasn't been measured.
   23	- All telemetry figures in this document can be regenerated with [`analyze_telemetry.py`](#analysing-recorded-telemetry), which uses only the Python standard library.
   24	- A conservatory examination panel listened to the system [from inside the moving car](#examination-in-the-car). That evaluation and its limits are described below.
   25	
   26	> **Scope.** This is an interior, driver-facing sound. Exterior pedestrian-warning sound (AVAS) is outside the scope of the project, and no regulatory compliance is claimed. The prototype was developed on a combustion test vehicle, whose telemetry stands in for an EV's (see [Scope and limits](#scope-and-limits)).
--- README 第 79-99 行 ---
   79	## System data flow
   80	
   81	```mermaid
   82	flowchart TD
   83	    A["Vehicle ECU"] -->|OBD-II protocol| B["vLinker Adapter\n(USB Serial)"]
   84	    CSV["CSV Test Files\ndata-tools/CSV_files/"] -->|play_data.py| OSC
   85	    B -->|"live_data.py\nlive_data_universal.py"| OSC["OSC /car · UDP 127.0.0.1:5005\n[rpm, load, speed]\n~20 Hz live · 10.4 Hz replay"]
   86	
   87	    OSC --> SYNTH
   88	
   89	    subgraph SYNTH ["Max MSP Synthesis Engine"]
   90	        direction TB
   91	        WT["Wavetable Module\n(Melodic Core)"]
   92	        GR["Granular Module\n(Organic Texture)"]
   93	        FX["FX Matrix\n(Spectral & Spatial Cohesion)"]
   94	        WT --> FX
   95	        GR --> FX
   96	    end
   97	
   98	    FX --> OUT["Audio Output"]
   99	```
--- README 第 107-121 行 ---
  107	OBD-II is a request/response protocol: the bridge asks for one parameter and waits for the ECU to answer. The ECU pushes nothing on its own. Measured over 22,367 frames across 18 drives (35.8 minutes of telemetry):
  108	
  109	| | measured |
  110	| --- | --- |
  111	| Median frame interval | 96 ms (10.4 Hz effective) |
  112	| Standard deviation | 2.5 ms |
  113	| 99th percentile | 98 ms |
  114	| Worst case | 254 ms (2.65× the median) |
  115	| Frames later than 100 ms | 162 (0.72%) |
  116	| Frames later than 150 ms | 9 (0.04%) |
  117	| Audio blocks between frames (64 smp @ 48 kHz) | median 72, worst 191 |
  118	
  119	For a polled serial protocol the link is stable: 2.5 ms of deviation on a 96 ms period. The rare outliers reach 2.65× the median, so the interpolation has to cope with a frame arriving nearly three times late. The audio engine runs about seventy times faster than its input, which puts almost all of the system's latency in the acquisition path.
  120	
  121	The 96 ms period comes from the protocol. `rec_data.py` issues three blocking queries and then sleeps a fixed 50 ms, so the time above that sleep is protocol cost: 15.3 ms per PID round-trip.

==============================================================================
## source: https://github.com/DasEtwas/enginesound (REST API readme, HTTP 200, fetched 2026-12-13 18:31:18 +0800)
README 正文 SHA-256: 082fcf9ec338c40e183ddd894029e6f0cbff9ebc593b507c1f7361c2f7131e63  字节: 4670
--- README 第 1-35 行 ---
    1	# enginesound
    2	
    3	GUI Application used to generate purely synthetic engine sounds with advanced options written in Rust
    4	
    5	loosely based on [this paper](https://www.researchgate.net/publication/280086598_Physically_informed_car_engine_sound_synthesis_for_virtual_and_augmented_environments "Physically informed_car engine sound synthesis for virtual and augmented environments")
    6	
    7	#### Reading the paper is highly recommended to understand the parameters
    8	
    9	## Features
   10	
   11	#### General ####
   12	* Variable engine parameters
   13	* Mono WAV recording
   14	* RON SerDe of engine parameters
   15	* Pseudorealistic acoustic pipe/chamber simulation (speed of sound, pipe end reflection) based on the above paper
   16	* Advanced clap-rs powered CLI
   17	* Intake, Exhaust and Engine vibrations mixing
   18	* Resonance dampening (can save your audio equipment and ears)
   19	
   20	#### GUI specific
   21	* Compilation of the GUI is enabled by default ("gui" feature, use `--no-default-features` to disable)
   22	* GUI made with conrod/glium
   23	* Real-time preview of parameters with `cpal` audio streaming
   24	* Real-time interactive parameter sliders with small descriptions
   25	* Record/Stop button
   26	* Dropping a config into the window loads the config
   27	* Save button to save the current parameters into a timestamped file in the current working directory
   28	* Reset sampler button to kill resonances in all acoustic chambers
   29	
   30	#### CLI specific
   31	* Headless mode which does not start audio streaming or a GUI
   32	* Config argument to specify the file containing RON-serialized parameters
   33	* Volume/rpm/length arguments to control master volume/engine rpm/recording length
   34	* Crossfade argument which cuts the recording in half, swaps the halves and crossfades the middle x seconds (reduces output length by x/2 seconds), used to make seamless loops
   35	* Warmup time argument to wait for the resonances in the acoustic chambers to be established before recording
--- README 第 44-72 行 ---
   44	realtime frequency domain display through FFT, and preset saving/loading capabilities.
   45	
   46	USAGE:
   47	    enginesound [FLAGS] [OPTIONS]
   48	
   49	FLAGS:
   50	        --help        Prints help information
   51	    -h, --headless    CLI mode without GUI or audio playback
   52	    -V, --version     Prints version information
   53	
   54	OPTIONS:
   55	    -c, --config <config>              Sets the input file to load as an engine config
   56	    -f, --crossfade <crossfade>        Crossfades the recording in the middle end-to-start to create a seamless loop,
   57	                                       although adjusting the recording's length to the rpm is recommended. The value
   58	                                       sets the size of the crossfade, where the final output is decreased in length by
   59	                                       crossfade_time/2.
   60	    -o, --output <output_file>         Sets the output .wav file path
   61	    -l, --length <reclen>              Sets the time to record in seconds. The formula for the recommended time to
   62	                                       record to get a seamless loop is as follows:
   63	                                       let wavelength = 120.0 / rpm;
   64	                                       let crossfade = wavelength * 2.0;
   65	                                       let reclen = audio_length + crossfade / 2.0;
   66	    -r, --rpm <rpm>                    Engine RPM
   67	    -q, --samplerate <samplerate>      Generator sample rate [default: 48000]
   68	    -v, --volume <volume>              Sets the master volume [default: 0.1]
   69	    -w, --warmup_time <warmup_time>    Sets the time to wait in seconds before recording
   70	```
   71	
   72	### GUI
--- README 第 99-101 行 ---
   99	## Licensing
  100	
  101	MIT License

==============================================================================
## source: https://github.com/Engine-Simulator/engine-sim-community-edition (REST API readme, HTTP 200, fetched 2026-12-13 18:31:14 +0800)
README 正文 SHA-256: e8e653f91ade4a66fab5bb6fcf28b48a6552bff650f3bb48edcdbeeb8a481aca  字节: 15978
--- README 第 1-33 行 ---
    1	# Engine Simulator - Community Edition
    2	
    3	[Click here to download the most recent release for Windows](https://github.com/Engine-Simulator/engine-sim-community-edition/releases/download/v0.1.14a/engine-sim-v0.1.14a.zip)
    4	
    5	[Please read the installation instructions below.](#installation-Instructions)
    6	
    7	## Project Status
    8	
    9	*Engine Simulator - Community Edition* is no longer actively maintained as it is being replaced by a newer and more capable version. To get updates on the state of this project, please join the community [Discord server](https://discord.com/invite/engine-sim-official) where I post updates actively. I also post video updates to my [YouTube channel](https://www.youtube.com/@AngeTheGreat).
   10	
   11	### Why is this project no longer open source?
   12	This repository is only for the distribution of the Engine Simulator application. You'll notice that there is no application code here. The version of Engine Simulator (v0.1.14a) being distributed here is almost identical to the open source version found [here](https://github.com/ange-yaghi/engine-sim), at least in terms of its core functionality. That version is 100% open-source and free to use for everyone. At the time that that codebase was released, I didn't think much of it and simply released the code for free so that others could learn from it. Since then, it has been used in a few game projects, usually with credit given (which I do appreciate). However, I was not very impressed with certain very high profile game studios using my work and pretending that it was actually their own creation. After that experience, I have been very hesitant about following an open source model for future projects. Going forward, I prefer to follow a model that does not rely on indirect income sources like advertisements, sponsorships, crowdfunding or corporate donations which is how many open-source projects are funded. I prefer the simpler model of creating an application and selling it for a reasonable price which I view as more honest.
   13	
   14	### What is the Patreon campaign for?
   15	The Patreon funds the development of the **new** Engine Simulator which has almost nothing in common with this project other than the concept. Do not join the Patreon if you intend to support the development of this project as it is no longer actively maintained.
   16	
   17	While I've been able to remove my dependence on YouTube sponsorships, this project does still require Patreon donations to be financially feasible. Please understand that while I appreciate all contributions to the Patreon, the income generated is not nearly enough for me to justify releasing the entire codebase for free (which took me thousands of hours of work to create). Also, my productivity does not magically increase as Patreon donations increase. I'm only a single person with limited hours in the day. Please do not join the Patreon if you want to "speed up development", it unfortunately doesn't work that way. In fact, I really don't need any more Patreon supporters right now as I am in a comfortable position financially to continue development for at least the next 1-2 years. Only join if you want behind the scenes updates and to get a closer look at the development of the game. Otherwise, it's probably best to wait until the general release on Steam. Thank you for understanding.
   18	
   19	## Introduction
   20	
   21	Welcome to *Engine Simulator - Community Edition*, the free version of *Engine Simulator* by [AngeTheGreat](https://www.youtube.com/@angethegreat). If you're a software developer, the original open-source *Engine Simulator* can be found [here](https://github.com/ange-yaghi/engine-sim).
   22	
   23	![Alt text](docs/public/screenshot.PNG?raw=true)
   24	
   25	*Engine Simulator* is an engine simulation game that allows you to build, run, test and actually *hear* your engine creations.
   26	
   27	## How to Download Engine Simulator
   28	
   29	[Click here to download the most recent release](https://github.com/Engine-Simulator/engine-sim-community-edition/releases/download/v0.1.14a/engine-sim-v0.1.14a.zip)
   30	
   31	[Click here](https://github.com/Engine-Simulator/engine-sim-community-edition/releases) for historical releases after v0.1.11a
   32	
   33	[Click here](https://github.com/ange-yaghi/engine-sim/releases) to go to releases v0.1.11a and before
--- README 第 64-70 行 ---
   64	| Z + Scroll | Volume |
   65	| X + Scroll | Convolution Level |
   66	| C + Scroll | High frequency gain |
   67	| V + Scroll | Low frequency noise |
   68	| B + Scroll | High frequency noise |
   69	| N + Scroll | Simulation frequency |
   70	| M | Increase view layer |

==============================================================================
## source: https://raw.githubusercontent.com/Jonas-Hack/Granular-Synthesis-for-Engine-Audio/main/README.md (HTTP 200, fetched 2026-12-13 18:32:55 +0800)
README 正文 SHA-256: 493f6d0a633990a56edfb0fb29989e868419af2bec4576472dc2be68d22f243d  字节: 2383
--- README 第 1-14 行 ---
    1	This is a small script, which uses granular synthesis to dynamically alter engine sounds in Unity.
    2	
    3	Inspired by <a href="https://youtu.be/pvrrCNxrMvg">this video</a> by Francesco Cucchiara.
    4	
    5	
    6	## Concept
    7	
    8	This script uses <a href="https://cmtext.indiana.edu/synthesis/chapter4_granular.php">granular synthesis</a> to dynamically mimic engine sounds.
    9	
   10	More specifically it makes use of granulation of sampled sound. The script doesn't speed up or pitch shift the input sound, but traverses it based on engine RPM.
   11	
   12	It separates an input sound into smaller sections called grains and adjusts them to avoid clipping.
   13	During runtime it chooses a grain, which resembles the wanted RPM of the virtual engine.
   14	To make the granulation less noticeable, grains are cross faded (through so called <a href="http://www.granularsynthesis.com/hthesis/envelope.html">envelopes</a>) and some variation (in the form of slightly randomized RPM) is added.
--- README 第 29-36 行 ---
   29	## Limitations
   30	
   31	This system has no information on when and for how long pistons are audible. 
   32	Therefore it may sometimes cut them off. 
   33	It may also lead to slightly irregular rhythms.
   34	This can make the granulation easy to hear and ruin the illusion of a continuous engine sound.
   35	Some way of adjusting the grain sizes and positions to encompass a single firing of the piston each could solve this problem.
   36	At this point, that is outside the scope of this little project. When using engines without clearly audible pistons, the results sound quite good, although slightly sci-fi.

==============================================================================
## source: https://github.com/Maxsimuss/EngineSynth (REST API readme, HTTP 200, fetched 2026-12-13 18:31:52 +0800)
README 正文 SHA-256: 0c1c953fbb68579e1ff5cc25f50ff4a96c0fd8b671559ea60747f99359ddff4e  字节: 781
--- README 第 1-3 行 ---
    1	# EngineSynth
    2	
    3	A tool to create engine noises for beamng!
--- README 第 19-28 行 ---
   19	# Simple Usage
   20	
   21	1. Drag and drop some percussive sounds into the samples area.
   22	> Notes:
   23	>   Total sample count must not be less than cylinder count.
   24	>   Drum kit samples like snares tend to sound nice.
   25	
   26	2. Select the number of cylinders, and power strokes per revolution.
   27	3. Name your engine, select the folder of your mod and hit render!
   28	4. You will get two beamng sounds: enginename_engine and enginename_exhaust

==============================================================================
## source: https://raw.githubusercontent.com/SyedOmarNooredu/Engine-sound-simulator---/master/README.md (HTTP 200, fetched 2026-12-13 18:32:54 +0800)
README 正文 SHA-256: 5de67372acd2be00a5497c36c942f5f3e2fdb053911f447cc8ab8c561fcc0b41  字节: 1058
--- README 第 1-1 行 ---
    1	# Engine Sound Simulator+++
--- README 第 3-10 行 ---
    3	Indirect fork of [engine sound simulator by jgardner8](https://github.com/jgardner8/engine-sound-simulator "Original repository")
    4	
    5	## Changes
    6	* Throttle key activation now works (using pynput)
    7	* More engines in engine_factory.py
    8	* random and sawtooth waves in synth.py
    9	* "Subie rumble" (a.k.a unequal exhaust sound)(WIP)
   10	* Rotary (WIP)(need to allow 2/3 strokes)

==============================================================================
## source: https://raw.githubusercontent.com/TheDIYGuy999/Rc_Engine_Sound/master/README.md (HTTP 200, fetched 2026-12-13 18:32:47 +0800)
README 正文 SHA-256: 411db5cea53fa6d26b735c46b371509b1632b39fd1f43da2fcd239514de4e677  字节: 3957
--- README 第 1-19 行 ---
    1	# This is an Arduino RC engine sound generator
    2	
    3	THIS PROJECT IS DEPRECATED! See new ESP32 version: https://github.com/TheDIYGuy999/Rc_Engine_Sound_ESP32
    4	
    5	It's based on the mojoEngineSim: https://github.com/BeigeMatchbox/mojoEngineSim
    6	
    7	GitHub repo: https://github.com/TheDIYGuy999/Rc_Engine_Sound
    8	
    9	Video: https://www.youtube.com/watch?v=EaOJE_GU5pk&t=58s (showing version 1.2)
   10	
   11	STL data for 3D printed housing: https://www.thingiverse.com/thing:2814025
   12	
   13	## Features:
   14	- Many selectable engine sounds and startup sounds for cars and trucks
   15	- Sound files up to 8bit, 16kHz, mono can be used
   16	- Works best with a PAM8403 amplifier module, connected to pin 3, via a 10kOhm potentiometer
   17	- The engine RPM is calculated according to RC signal input on pin 2
   18	- Gear shifting is simulated in "curves.h"
   19	- Use an Arduino Pro Mini 5V, 16MHz
--- README 第 52-61 行 ---
   52	## Ho to create new sound arrays:
   53	
   54	### Audacity:
   55	- Import the sound file you want in Audacity
   56	- Convert it to mono, if needed
   57	- on the bottom left, select project frequency 16000kHz
   58	- cut the sound to one engine cycle. Zoom in to find the exact zero crossing
   59	- adjust the volume, so that the entire range is used
   60	- select > export audio > WAV > 8-bit-PCM
   61	- note, that the files should be as short as possible: around 0.3s for idle and 1s for start

==============================================================================
## source: https://github.com/TheDIYGuy999/Rc_Engine_Sound_ESP32 (REST API readme, HTTP 200, fetched 2026-12-13 18:31:16 +0800)
README 正文 SHA-256: 7426abebbfe3646e5a971f49a27faf358c8ac021a1bf6a79eeb8708c35694c11  字节: 37303
--- README 第 1-13 行 ---
    1	# This is an Arduino RC engine sound & light controller for ESP32
    2	
    3	[![GitHub latest release version](https://img.shields.io/github/v/release/TheDIYGuy999/Rc_Engine_Sound_ESP32.svg?style=flat)](https://github.com/TheDIYGuy999/Rc_Engine_Sound_ESP32/releases/latest)
    4	[![Github All Releases download count](https://img.shields.io/github/downloads/TheDIYGuy999/Rc_Engine_Sound_ESP32/total.svg?style=flat)](https://github.com/TheDIYGuy999/Rc_Engine_Sound_ESP32/releases/latest)
    5	[![GitHub contributors](https://img.shields.io/github/contributors/TheDIYGuy999/Rc_Engine_Sound_ESP32.svg?style=flat)](https://github.com/TheDIYGuy999/Rc_Engine_Sound_ESP32/graphs/contributors)
    6	
    7	It's based on the ATmega 328 version: https://github.com/TheDIYGuy999/Rc_Engine_Sound
    8	and on bitlunis Halloween example: https://github.com/bitluni/MotionPumpkin
    9	
   10	Wiring and software installation instructions see further down.
   11	Arduino IDE or Visual Studio Code (with Platform IO extension) are supported.
   12	
   13	Video series: https://www.youtube.com/playlist?list=PLGO5EJJClJBCjIvu8frS7LrEU3H2Yz_so
--- README 第 58-86 行 ---
   58	## Features:
   59	- Unique vehicle mass inertia simulation (connect your crawler type ESC to pin 33). Throttle output is altered during shifting of a mechanical 3 speed transmission for smooth shifting, gear protection and realistic sound. Works just fine with TAMIYA 3 speed transmissions. Should work as well with crawler 2 speed transmissions. The ESC is controlled by a state machine with the following states: driving forward & reverse (varible acceleration, depending on throttle position), neutral, braking forward & reverse (variable deceleration with fine granularity, according to "reverse throttle" position). It also allows to control the brake lights, the brake sound, the reversing light & the reversing beep sound properly. Acceleration & deceleration (coasting & braking) are adjustable separately for each gear to ensure maximum realism.
   60	- Unique "virtual clutch" allows to rev the engine below an adjustable ESC output speed. Above, the clutch engages and ensures, that the engine sound is in synch with the wheel RPM. Sounds and behaves just great in combination with a shifting transmission!
   61	- Simulated automatic transmission with torque converter (if your vehicle does not have a real shifting transmission)
   62	- Simulated double clutch transmission
   63	- simulated, manually shifted 3 speed transmission (new in v5.5)
   64	- Virtual, switchable neutral allows to rev the engine while standing still
   65	- Jake brake (simulated pneumatic engine brake, mainly used in US trucks)
   66	- Tracked mode (dual throttle input on CH2 & CH3, for tanks, diggers etc. No ESC control support in this mode. (New in v4.5)
   67	- Tank cannon sound & flash (New in v4.6)
   68	- Triggering multiple latching and non latching actions (sounds, lights) per analog channel, using the rcTrigger library (New in v4.7, still experimental)
   69	- Many selectable sounds: engine cranking, engine idling, engine revving, turbo whining, diesel ignition "knock", wastegate valve, horns, sirens, reversing beep, air brake, parking brake, gear shifting etc.
   70	- Realistic engine sound is mixed together on the fly from up to 4 sounds: engine idling, turbo, wastegate (all with variable sampling rate), Diesel ignition knock (fixed sampling rate, so it does not vary in pitch)
   71	- Load (throttle position) dependent volume sounds: idle, rev, Diesel knock
   72	- Engine RPM dependent volume sounds: turbo, wastegate
   73	- Dozens of engine & other sounds included, you can also compose your own, using Audacity and bitlunis conversion tool (link above)
   74	- Engine RPM range and inertia adjustable, volume of all sounds adjustable, engine sounds separatly for load and idling.
   75	- Many other paramerets can be adjusted. All adjustments are easily accessible in "adjustmentsXyz.h"
   76	- Sound files up to 22'050Hz, 8bit, mono can be used
   77	- Compatible input signals: PWM, PPM, SBUS (inverted & non inverted signals), IBUS
   78	- Works best with a PAM8403 amplifier module, connected to pin 25 & 26, via 10kOhm resistors & a 10kOhm potentiometer (see schematic below)
   79	- The engine RPM is calculated according to RC signal input on pin 13 *** CAUTION, 3.3V max. on all pins! *** 330 Ohm resistors on all I/O pins recommended!
   80	- Non linear throttle curves can be generated in "curves.h"
   81	- Light effects: headlights (high & low beam), tail lights, brake lights, fog lights, roof lights, cab lights, reversing light, indicators (turn signals), hazard lights, blue light etc. (max. 12 outputs)
   82	- Engine vibration simulation, using a shaker motor with excentric weight: Strong vibration while cranking, medium wlile idling, slight while revving
   83	- Adjustable volume (via remote)
   84	- Use an ESP32, CPU frequency must be set to 240MHz
   85	- Eagle schematic & board file included. Pre made Gerber files allow you to order your board easily.
   86	- included, easy to use .wav to .h sound file converter
--- README 第 115-127 行 ---
  115	## How to create new .h sound files:
  116	
  117	### Audacity:
  118	- import the WAV sound file you want in Audacity
  119	- convert it to mono, if needed
  120	- on the bottom left, select project frequency 22'050Hz
  121	- search for a cyclic pattern in the idle sound (the amount of ignition pulses is usually the same as the cylinder number), cut the "idle" sample to exactly this length, have a close look at the zero crossings to avoid clicking noises. The loudest peak should always be at the end of the sample.
  122	- do the same with the "rev" sound. It will be 2 - 4 times shorter than the "idle" sample, depending on the engine and rpm of the "rev" sample
  123	- change the "Rate" (dropdown on the left of the sample) of the "rev" sample, until the length is the same as in the "idle" sample. This is very important!
  124	- duplicate a part of the "rev" sample (the one with the original, unchanged "Rate" speed). This is the "knock" sample. Cut it to this max length: "Idle" length / number of cylinders / rpm range "MAX_RPM_PERCENTAGE" (usually 2 - 4 or 200 - 400%)
  125	- adjust the volume of all samples, so that the entire dynamic range is used
  126	- you may also want to apply high pass or low pass filters to fine tune the sound
  127	- select > export audio > selected audio > WAV > 8-bit-PCM
--- README 第 146-148 行 ---
  146	- adjust the transition from the "idle" to the "rev" sound, using "revSwitchPoint", "idleEndPoint", "idleVolumeProportionPercentage". This step is very important and can make a huge difference!
  147	
  148	### Compile the new sketch:

==============================================================================
## source: https://raw.githubusercontent.com/Wasabules/revforge/main/README.md (HTTP 200, fetched 2026-12-13 18:33:00 +0800)
README 正文 SHA-256: 30aca3d31654d5bc916c8991c3f47fdc1a5ad749f6d4c3818d5caa4dba41264f  字节: 25799
--- README 第 5-9 行 ---
    5	**Build an engine, fit it to a car, then listen to it from anywhere: a real-time physical simulation of a car and its sound, with a dependency-free C++20 core played in the browser through WebAssembly.**
    6	
    7	**[Try it in your browser](https://wasabules.github.io/revforge/)** (sound on, ideally with headphones).
    8	
    9	There are no audio samples. Everything you hear is computed sample by sample from the same model that makes the car move: the torque comes from the engine you built, the engine speed from the clutch and gearbox you chose, and the sound from what the gas does on its way out.
--- README 第 81-107 行 ---
   81	## How the sound is made
   82	
   83	```mermaid
   84	flowchart LR
   85	  subgraph Engine
   86	    C[Cylinders<br/>pressure, valve lift,<br/>cycle-to-cycle variation] --> H[Headers<br/>firing order, banks]
   87	    H --> T[Turbine]
   88	    T --> J[Turbulence<br/>jitter and flow noise]
   89	  end
   90	  J --> L[Exhaust line<br/>transfer matrices,<br/>partitioned convolution]
   91	  L --> P
   92	  subgraph Other sources
   93	    I[Intake] --> P
   94	    B[Engine block] --> P
   95	    G[Gearbox] --> P
   96	    S[Starter] --> P
   97	    R[Tyres and wind] --> P
   98	  end
   99	  P[Placed sources<br/>distance, directivity, ground,<br/>body shielding, air absorption] --> E[Head model<br/>or cabin filters]
  100	  E --> O[Level mapping<br/>then limiter]
  101	```
  102	
  103	- **The driving model** integrates torque, inertia, clutch, gearbox and tyres at a fixed 1 ms step, and drives the sound with the engine's *real* speed and load.
  104	- **The exhaust line is computed from its geometry** with acoustic transfer matrices (pipes, catalyst, resonator, muffler, open end), then applied by partitioned convolution. All of the gas goes through it, so harmonics sweep past a fixed timbre instead of dragging resonances along with them.
  105	- **Every source is in pascals at 1 m**, then travels to the listener: 1/r and delay (so Doppler), tailpipe directivity after Levine and Schwinger, ISO 9613-1 air absorption, ground reflection, shielding by the body after Maekawa, and a spherical head model after Brown and Duda. No per-position gains.
  106	- **The gearbox noise comes from its causes:** transmission error at tooth-mesh frequency, following the shafts rather than the engine, and idle rattle computed from loose gears in their backlash, which stops when you press the clutch.
  107	- **A real level meter** (IEC 61672 A-weighting, fast) produces the dB(A) figure. The level then gets compressed for your speakers, because they can't play 40 to 130 dB.
--- README 第 152-168 行 ---
  152	## Use it as a library
  153	
  154	The core is also a library for games, in C (`revforge.h`), native or WebAssembly, with an npm package. The game's physics
  155	keeps the body; Revforge takes what turns and touches the road. Physics in the game thread, sound alone in the audio thread,
  156	the state passed between them through lock-free mailboxes. Several cars, no global state: two cars with the same inputs sound
  157	the same to the bit.
  158	
  159	```c
  160	revforge_car* car = revforge_car_create("hot_hatch_turbo", 48000, NULL);
  161	revforge_car_set_driver(car, REVFORGE_DRIVER_PEDALS);
  162	revforge_car_crank(car);
  163	revforge_car_set_controls(car, 1.0f, 0.0f, 0.0f);    /* throttle, brake, clutch */
  164	revforge_car_process(car, left, right, 128);         /* physics and sound for one block */
  165	```
  166	
  167	A car can be a JSON file in the format of `presets/presets.json`; a game with its own physics can drive the sound alone from
  168	rpm and load; a game camera gets its true Doppler and clean cuts; a spatializer gets six dry tracks in pascals. Build with

==============================================================================
## source: https://raw.githubusercontent.com/YigitSalihEmecen/Engine_Sim/main/README.md (HTTP 200, fetched 2026-12-13 18:32:57 +0800)
README 正文 SHA-256: 098329b3292729285c3cc23456daff0d151576c1e5789f5ba67238c1d985b0c1  字节: 4423
--- README 第 3-7 行 ---
    3	# Engine Sim
    4	
    5	**Procedural car engine audio for the browser.**
    6	No samples, no dependencies. Every sound is synthesised live from firing geometry
    7	and a simulated drivetrain, using nothing but the Web Audio API.
--- README 第 42-57 行 ---
   42	## What makes it sound like a car
   43	
   44	- **Every firing is its own event.** An AudioWorklet fires each cylinder at its
   45	  real crank angle, with cycle-to-cycle variation, timing jitter and the odd
   46	  misfire. A cross-plane V8 burbles because its banks fire unevenly, and nobody
   47	  had to tune that in.
   48	- **Physical exhaust.** Digital waveguide pipes feed a collector and a reactive
   49	  muffler, with shock-front rasp under load.
   50	- **Compliant drivetrain.** Engine, clutch, gearbox and wheels are joined by a
   51	  torsional spring with backlash, so gear-lash clunk, shuffle and clutch slip
   52	  emerge from the physics. The gearbox is designed for each engine × car pair.
   53	- **Dynamics.** A bark when you stab the throttle, and exhaust pops that depend
   54	  on heat, revs and how hard you lifted.
   55	- **Bolt-on turbo.** Spool whine, flow rush, blow-off valve and the
   56	  compressor-surge *stu-stu-stu*. It works on any engine and fades out cleanly
   57	  through gear changes.
--- README 第 98-98 行 ---
   98	MIT licence.

==============================================================================
## source: https://raw.githubusercontent.com/buntine/CarEngines/master/README.md (HTTP 200, fetched 2026-12-13 18:32:56 +0800)
README 正文 SHA-256: 0ee75a7dcd53b6be17dcb18065426e3cb1df5aa9742e2c87388837d93e900480  字节: 571
--- README 第 1-1 行 ---
    1	# Simple Engine Sounds with the WebAudio API
--- README 第 3-3 行 ---
    3	Some simple techniques for generating car engine sounds in Javascript games. This is a companion to my [blog post on this topic](https://dev.to/buntine/simple-technique-for-car-engine-sounds-in-video-games).

==============================================================================
## source: https://raw.githubusercontent.com/dr-week/CAR-SOUND-CHANGER/main/README.md (HTTP 200, fetched 2026-12-13 18:33:04 +0800)
README 正文 SHA-256: 23f8f01df0fac9a7fca0116f407b05b318afa5f17563c42b569c993890f76961  字节: 11238
--- README 第 8-9 行 ---
    8	### **PROJECT AURA // ENTERPRISE DIGITAL COCKPIT & PROCEDURAL ACOUSTIC ENGINE**
    9	*Autonomous Cockpit Operating Infrastructure • Real-Time Procedural DSP • Dual-Node Distributed Architecture*
--- README 第 48-65 行 ---
   48	```mermaid
   49	flowchart TB
   50	    subgraph "VEHICULAR SENSOR & TELEMETRY BUS"
   51	        OBD["OBD-II / CAN-Bus Adapter (ELM327)"]
   52	        GNSS["Hardware GPS / GNSS Sensor Deck"]
   53	        SWC["Steering Wheel Control Matrix (ADC / KeyMap)"]
   54	    end
   55	
   56	    subgraph "DANGER LABS HARDWARE ADAPTATION LAYER (HAL)"
   57	        HAL_BR["Android Native HAL & JNI Bridge"]
   58	        SSE_SRV["Low-Latency SSE Telemetry Daemon (:8088)"]
   59	        REST_SRV["Cross-Device REST Transfer Engine (:8888)"]
   60	    end
   61	
   62	    subgraph "AURA CORE DOMAIN (AIR-GAPPED COMPUTATION)"
   63	        PHYS["Kinematic Physics & Dynamic Gear Calculator"]
   64	        SYNTH["Procedural Harmonic Waveform Synthesizer"]
   65	        SESS["Mission Session & Diagnostic Black-Box"]

==============================================================================
## source: https://raw.githubusercontent.com/jgardner8/engine-sound-simulator/master/README.md (HTTP 200, fetched 2026-12-13 18:32:58 +0800)
README 正文 SHA-256: a31780ccbaa5caaeba2770e36ec88599fd8b49b8bcaa7ed9064a1b5af28f286e  字节: 468
--- README 第 1-9 行 ---
    1	Engine Sound Simulator
    2	======================
    3	Simulates engine sounds from first principles
    4	
    5	## Run
    6	```
    7	pip install -r requirements.txt --user
    8	python main.py
    9	```

==============================================================================
## source: https://github.com/markeasting/engine-audio (REST API readme, HTTP 200, fetched 2026-12-13 18:31:19 +0800)
README 正文 SHA-256: 536d43780339eba59943a92d3c81dd1477631537e8036794b02c527e1d8373ec  字节: 389
--- README 第 1-5 行 ---
    1	# Engine sound simulator 🏎️
    2	Enjoy this little tech experiment! The physics code is loosely based my [XPBD solver](https://github.com/markeasting/THREE-XPBD), but using a single dimension (rather than 3). 
    3	
    4	Live demo: https://markeasting.github.io/engine/
    5	

==============================================================================
## source: https://raw.githubusercontent.com/nicholas477/EngineSimulatorPlugin/main/README.md (HTTP 200, fetched 2026-12-13 18:32:48 +0800)
README 正文 SHA-256: edb71e7c4da5aa19ef9fa95fe2aa10520c6b1bf19b76963e7d7f5e442daba681  字节: 1649
--- README 第 2-21 行 ---
    2	# EngineSimulatorPlugin
    3	
    4	This plugin integrates EngineSimulator into the Chaos Vehicle simulation. The plugin provides a vehicle movement component that subclasses `UChaosWheeledVehicleMovementComponent`, and as such it is a drop-in replacement for Unreal's vehicle movement.
    5	
    6	# Usage
    7	
    8	Currently this plugin only supports Unreal Engine 5.1+
    9	
   10	This guide also assumes that your project is using Chaos vehicles or the Vehicle Template.
   11	
   12	1. Download the plugin from the Releases page, put it into your project's plugin folder and enable it inside your project's plugin settings.
   13	2. Open your vehicle blueprint. Select your Chaos Vehicle Movement Component, and change the Component Class from `ChaosWheeledVehicleMovementComponent` to `EngineSimulatorWheeledVehicleMovementComponent`
   14	![ReplaceComponentClass](https://user-images.githubusercontent.com/8600772/226207696-951aaae3-2547-40ae-81bf-407d0fb5bed6.png)
   15	3. Add in a `EngineSimulatorAudio` component.
   16	4. Add in a Gear-Up and Gear-Down input binding, and call SetEngineSimChangeGearUp and SetEngineSimChangeGearDown
   17	![gear_change](https://user-images.githubusercontent.com/8600772/226207860-61120a57-6a01-4a57-bf23-aa2049ff0b5c.png)
   18	
   19	To change the engine, edit [main.mr](Resources/assets/main.mr). All of the Engine Simulator config files are in the Resources folder.
   20	
   21	That is all you need to do to get started with this plugin. Extra data (such as RPM, HP, number of gears, engine name, etc) can be accessed through the `LastEngineSimulatorOutput` variable on the movement component.

==============================================================================
## source: https://raw.githubusercontent.com/r00ta/pimp-my-engine/master/README.md (HTTP 200, fetched 2026-12-13 18:33:02 +0800)
README 正文 SHA-256: 452a46cc30538f8f9bf5dcc14c36e6a597769830eb577b057dee61b79cb47bbf  字节: 714
--- README 第 1-1 行 ---
    1	# pimp-my-engine
--- README 第 3-13 行 ---
    3	This project aims to make your cheap car sound like a Ferrari. How? 
    4	
    5	Pretty simple to be honest: you will need just
    6	
    7	1) a raspberry pi (or a laptop)
    8	2) connect the AUX of the raspberry pi to the car radio
    9	3) plug an OBDII dongle in your car (like this http://www.obdlink.com/sxusb/) 
   10	4) run the main application of this project.
   11	5) Raise the volume and cover your ears baby.
   12	
   13	The main idea is to generate the sound of a sporty car based on the RPM your the car. 

==============================================================================
## source: https://raw.githubusercontent.com/rdoerfler/ptr-model/main/README.md (HTTP 200, fetched 2026-12-13 18:33:01 +0800)
README 正文 SHA-256: 580a143e8def589475654a40aa6a4de56af8a39b3663bff5abb8999cfc400457  字节: 9600
--- README 第 1-32 行 ---
    1	# Pulse-Train-Resonator Model
    2	
    3	**Physics-Informed Neural Engine Sound Synthesis**
    4	
    5	This repository contains the implementation and trained models for the 
    6	Pulse-Train-Resonator (PTR), a deep learning architecture for engine sound 
    7	synthesis that directly models combustion pressure pulses and exhaust 
    8	propagation through differentiable synthesis components.
    9	
   10	Presented at [EUSIPCO 2026](https://eurasip.org/Proceedings/Eusipco/Eusipco2026/pdfs/0000076.pdf), 
   11	the 34th European Signal Processing Conference, Bruges, Belgium, pp. 76-80.
   12	
   13	## Overview
   14	
   15	Engine sounds originate from sequential combustion pressure pulses rather 
   16	than sustained harmonic oscillations. While existing neural synthesis methods 
   17	model the resulting spectral characteristics, PTR directly models the 
   18	underlying pulse structure: parameterized pressure waves aligned to engine 
   19	firing patterns, propagated through differentiable Karplus-Strong resonators 
   20	simulating exhaust acoustics.
   21	
   22	The model is trained on the Procedural Engine Sounds Dataset and 
   23	demonstrates consistent generalization across diverse engine configurations, 
   24	achieving improved audio reconstruction compared to harmonic-plus-noise 
   25	baselines using identical network architecture.
   26	
   27	## Key Features
   28	
   29	- **Physics-informed pulse synthesis** incorporating thermodynamic pitch 
   30	  modulation and valve-dynamics envelopes
   31	- **Differentiable Karplus-Strong resonators** for exhaust system acoustic modeling
   32	- **Firing-order sequencing** with per-cylinder parameterization
--- README 第 138-162 行 ---
  138	## Results
  139	
  140	PTR consistently outperforms the HPN baseline across three engine 
  141	configurations, achieving 5.7% improvement in total validation loss and 21% 
  142	improvement in audio reconstruction on unseen data.
  143	
  144	| Dataset | HPN Harm. | HPN STFT | HPN Total | PTR Harm. | PTR STFT | PTR Total |
  145	|---------|-----------|----------|-----------|-----------|----------|-----------|
  146	| A       | 0.107     | 1.781    | 0.944     | **0.090** | **1.649**| **0.872** |
  147	| B       | 0.059     | 1.824    | 0.943     | **0.055** | **1.754**| **0.907** |
  148	| C       | 0.166     | 2.093    | 1.132     | **0.117** | **2.017**| **1.069** |
  149	| Mean    | 0.111     | 1.899    | 1.006     | 0.088     | 1.807    | 0.949     |
  150	
  151	## Dataset
  152	
  153	This work utilizes the **Procedural Engine Sounds Dataset**, a comprehensive collection of procedurally generated engine audio with time-aligned control annotations.
  154	
  155	- 19 hours of engine audio across varied operating conditions
  156	- Time-aligned RPM, torque, throttle, and DFCO annotations
  157	- Multiple engine configurations and acoustic scenarios
  158	- Systematic coverage of engine operating parameters
  159	
  160	**Dataset Availability:**
  161	- **Zenodo**: https://doi.org/10.5281/zenodo.16883336
  162	- **Hugging Face Datasets**: https://huggingface.co/datasets/rdoerfler/procedural-engine-sounds
--- README 第 206-224 行 ---
  206	## License
  207	
  208	This project is licensed under the Creative Commons Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0). See the `LICENSE` file for details.
  209	
  210	**You are free to:**
  211	- Share — copy and redistribute the material in any medium or format
  212	- Adapt — remix, transform, and build upon the material
  213	
  214	**Under the following terms:**
  215	- Attribution — You must give appropriate credit and indicate if changes were made
  216	- NonCommercial — You may not use the material for commercial purposes
  217	
  218	For commercial use, please contact the author.
  219	
  220	## Additional Resources
  221	
  222	- **Paper**: [Physics-Informed Neural Engine Sound Modeling with Differentiable Pulse-Train Synthesis](https://eurasip.org/Proceedings/Eusipco/Eusipco2026/pdfs/0000076.pdf), EUSIPCO 2026, pp. 76-80 (preprint: [arXiv:2603.09391](https://arxiv.org/abs/2603.09391))
  223	- **Audio Examples**: Supplementary audio examples demonstrating model outputs are available at: https://rdoerfler.github.io/ptr-model-page/
  224	- **Dataset**: Procedural Engine Sounds Dataset on [Zenodo](https://doi.org/10.5281/zenodo.16883336) and [Hugging Face](https://huggingface.co/datasets/rdoerfler/procedural-engine-sounds)

==============================================================================
## source: https://raw.githubusercontent.com/zolaski333/EngineLab/main/README.md (HTTP 200, fetched 2026-12-13 18:32:59 +0800)
README 正文 SHA-256: 600568fc16353a12d0677dd491b6d3f400e3c3674b616b238373eaf4b673d990  字节: 23977
--- README 第 8-24 行 ---
    8	**An engine simulator whose sound comes from the simulated gas dynamics, not
    9	from samples.** Written in C++20 with JUCE.
   10	
   11	EngineLab simulates an engine cycle by cycle — induction, combustion, exhaust —
   12	and makes that simulation *audible*: the exhaust sound is the pressure actually
   13	computed at the valves, propagated through a quasi-1-D duct network out to the
   14	tailpipe and radiated to a pair of virtual microphones.
   15	
   16	Design an engine, draw its exhaust system, put it on the dyno, listen to it.
   17	
   18	![EngineLab main window: the 2JZ-like turbo six in X-ray after a dyno run, with its torque and power curves, the tachometer and live channels](docs/media/main-window.png)
   19	
   20	> **Project status: early.** The physics, tooling and real-time pipeline are
   21	> solid and heavily tested. The sound is not there yet: in blind listening
   22	> against real recordings, engines are recognisable by their cylinder count and
   23	> firing rhythm, but not yet as a specific engine. Closing that gap, for every
   24	> engine and without per-engine tuning, is the goal — see [VISION.md](VISION.md).
--- README 第 56-57 行 ---
   56	Large engines (V8, V12) can fall below real time on a modest CPU; the realtime
   57	factor is shown in the diagnostics.
--- README 第 63-73 行 ---
   63	### Physics
   64	
   65	- **Control-volume gas network** coupled to slider-crank kinematics, injection,
   66	  flame propagation, torque derived from cylinder pressure, friction and pumping
   67	  losses, turbocharging, and the driveline all the way to the vehicle.
   68	- **Conservative quasi-1-D intake and exhaust**: every duct is meshed and
   69	  solved, with signed SI mass flow at the valves, characteristic waveguides, a
   70	  thermal wall model, and a passive radiation load at the outlet.
   71	- **Physical exhaust elements**: primaries, collectors, junctions, X-pipes,
   72	  H-pipes, resonators, expansion chambers (Munjal), porous packing (Delany-Bazley),
   73	  catalysts and multiple outlets.
--- README 第 101-112 行 ---
  101	### Audio
  102	
  103	- **The exhaust path is driven entirely by simulated pressure.** No preset,
  104	  noise source or blowdown oscillator is mixed into that physical path.
  105	- Separate, individually soloable layers for intake, structure, the starter and
  106	  forced induction (compressor, turbine, wastegate, dump valve).
  107	- **Structural NVH modes** of the head and block, estimated per engine family or
  108	  configured from measured, sourced data.
  109	- The real-time audio callback performs **no allocation, no locking and no file
  110	  access**; physics telemetry crosses lock-free SPSC queues.
  111	- **Declarative, hot-reloadable voicing** (`voicing/*.yaml`): the mix is data,
  112	  not code.
