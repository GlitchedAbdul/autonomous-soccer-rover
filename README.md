# Autonomous Soccer Rover

A tracked rover built to find colored balls, grab them with a claw, and kick them, all on its own. It runs on a single Raspberry Pi Pico 2.

Built by a team of three for ECE 3331 (Robotics Project Laboratory) at Texas Tech University, Spring 2026.

## Demo video

[![Watch the demo video](images/demo-thumbnail.jpg)](https://youtu.be/xN93ebTTdXk)

[Watch the demo on YouTube](https://youtu.be/xN93ebTTdXk) (1 minute)

| Side | Front |
|---|---|
| ![Rover from the side](images/rover.jpg) | ![Rover from the front](images/rover-front.jpg) |

This repository covers the rover as a whole and goes deepest on the **movement and power system**, which was my part: the H-bridge PCB, motor drive, power distribution, and overcurrent protection.

## How it works

1. The camera looks for red, green, or blue balls.
2. If it sees one, the rover drives toward it. If not, it turns.
3. An ultrasonic sensor on a servo sweeps the area to find the ball's distance and angle.
4. The rover lines up, drives in, and closes the claw.
5. A color sensor above the claw identifies the ball.
6. The claw opens and a solenoid kicks the ball.

![System diagram](images/system-diagram.png)

| Claw, solenoid, and color sensor | Electronics bay |
|---|---|
| ![Claw and kicker](images/claw-and-kicker.jpg) | ![Wiring](images/wiring.jpg) |

## Motor driver: from a custom H-bridge to the L298N

### The custom board

I started with a discrete H-bridge: four MOSFETs (two AO3401A P-channel and two BS170F N-channel) with 4N25 optocouplers between the Pico's control signals and the motor side. I simulated the bridge in LTspice, then laid it out in KiCad.

![H-bridge schematic](images/h-bridge-schematic.png)

### What went wrong, and the redesign

The first board had real problems:

| Problem on the first board | Fix on the second board |
|---|---|
| Motor ground and logic ground were not properly connected, so switching was unreliable | Joined the two grounds with a net tie |
| No solid return path, which added noise | Added a ground plane on the bottom layer |
| Long, inefficient traces | Rerouted with shorter paths |
| A header hole was too small to solder | Corrected the footprints |

| First board | Redesigned layout | Assembled board |
|---|---|---|
| ![First board](images/h-bridge-rev1.jpg) | ![Redesigned layout](images/h-bridge-layout.png) | ![Assembled board](images/h-bridge-front.jpg) |

### Why the final rover uses an L298N

The redesigned board drove the motors in a straight line, but it could not supply enough current for reliable turns. Tank-style turning loads the motors much more than driving straight does.

The final rover uses an L298N dual H-bridge, with one channel per motor, powered straight from the battery instead of the 5 V rail. That gave the motors enough torque to turn reliably.

## Power

![Movement and power diagram](images/movement-diagram.png)

The 9.6 V battery feeds two separate paths:

- **Motors:** straight to the L298N
- **Electronics:** through a buck converter to a 5 V rail for the Pico 2, sensors, and protection circuit

| Buck converter and Pico 2 |
|---|
| <img src="images/buck-converter.jpg" width="420" alt="Buck converter reading 4.96 V next to the Pico 2"> |

Keeping the paths separate helps keep motor noise and current spikes away from the electronics.

## Overcurrent protection

If a wheel gets blocked, motor current rises quickly. The protection circuit detects that and sends a fault signal to the Pico:

1. Each motor channel's current passes through a 0.1 Ω, 10 W sense resistor.
2. An LM324 op-amp amplifies the small voltage across it.
3. A comparator module checks it against a threshold set with a potentiometer.
4. If it is too high, the module signals the Pico.

The amplifier was needed because the comparator module required about 0.47 V to trigger, while 1 A through 0.1 Ω produces only 0.1 V. A non-inverting gain of 11 (100 kΩ and 10 kΩ) raises that to 1.1 V.

| Sense resistors | LM324 amplifier | Comparator module |
|---|---|---|
| ![Sense resistors](images/sense-resistors.jpg) | ![Op-amp](images/op-amp.jpg) | ![Overcurrent module](images/overcurrent-module.jpg) |

## Code

The rover runs MicroPython. All the files in `code/` go on the Pico 2 together, and `main.py` runs the loop described above.

| File | What it does |
|---|---|
| `main.py` | Main loop: look, approach, grab, identify, kick |
| `motors.py` | Drive, turn, and stop, plus reading the overcurrent fault pins |
| `encoder.py` | Distance traveled (rebuilt, see below) |
| `scanner.py` | Sweeps the ultrasonic sensor to find the closest object |
| `sensors.py` | Color sensor, solenoid, and obstacle sensors |
| `claws.py` | Claw servos |
| `camera.py` | Finds the ball by color and estimates its distance |
| `arducam.py` | Camera driver |
| `tcs34725.py` | Color sensor driver from Adafruit (MIT license) |

Things to know about this version:

- **`encoder.py` is a rebuild.** The original was not saved, so it was rewritten from the example in our report. Its pin numbers are placeholders, and it has not been run on the rover.
- **The fault check is not called in the main loop.** `motors.py` can read the overcurrent signal, but `main.py` does not use it yet. The same goes for the obstacle sensors in `sensors.py`.
- **The loop stops if no ball is found.** If both ultrasonic scans find nothing, `main.py` hits an error and shuts the motors off instead of searching again.

## Main parts

| Part | Use |
|---|---|
| Raspberry Pi Pico 2 | Main controller |
| Dagu Rover 5 chassis | Tracks and two DC motors |
| L298N | Final motor driver |
| LM2596 buck converter | 5 V supply |
| LM324AN | Current-sense amplifier |
| ArduCam OV2640 | Ball detection |
| HC-SR04 (3) | Ball distance and obstacle sensing |
| TCS34725 | Ball color |
| SG90 servos (3) | Claw and ultrasonic sweep |
| 5 V solenoid | Kicker |
| LM393 optical encoders (2) | Distance traveled |

## What I would do differently

- **Use MOSFETs sized for the motors' stall current.** The BS170F is a small-signal part, which limits how much current the bridge can carry.
- **Use much wider motor traces.** The board uses 0.2 mm traces throughout, which is fine for signals but too thin for motor current.
- **Move the breadboard circuits to a PCB** to cut down on loose wires.

## Repository layout

```text
code/                   MicroPython code for the Pico 2
hardware/h-bridge/      KiCad project and fabrication files (gerbers)
hardware/simulation/    LTspice simulation of the H-bridge
images/                 Photos and diagrams
```

## Team

- **Abdullah Bin Sharif:** movement and power system, H-bridge PCB, overcurrent protection, and system integration
- **Ian Alvarado:** 3D design and printing, and camera ball detection
- **Angel Garcia:** color sensing, ultrasonic scanning, claw and kicker, encoders, and obstacle avoidance

We wrote and tested the rover's code together as a team.

The comparator module was a course-provided board.
