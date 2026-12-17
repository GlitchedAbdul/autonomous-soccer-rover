import time
import claws
import gc
from motors import MotorDriver
from scanner import Scanner
from sensors import get_color, fire_solenoid
import camera   # camera module

# ---------------- INIT ----------------
motors = MotorDriver(1, 0, 3, 2)
scanner = Scanner()

# ---------------- TUNING ----------------
motors.stop_buffer = 0.5
CENTER_OFFSET = 0
TURN_GAIN = 1.2
DEAD_ZONE = 10   # degrees


# ---------------- CAMERA SCAN ----------------
def camera_scan_3x():
    print("\n[CAMERA] Scanning...")

    distances = []

    for i in range(2):
        gc.collect()

        result = camera.scan_ball()

        if result is None:
            print(f"[CAM {i+1}] No data")
            continue

        colour, cx, dist = result
        print(f"[CAM {i+1}] colour={colour}, cx={cx:.2f}, dist={dist}")

        if dist is not None:
            distances.append(dist)

        time.sleep(0.3)

    if len(distances) == 0:
        print("[CAMERA] No detection")
        return None

    avg_dist = sum(distances) / len(distances)
    print(f"[CAMERA] Avg distance = {avg_dist:.1f} cm")

    return avg_dist


# ---------------- TURN 90 IF NOTHING FOUND ----------------
def turn_left_90():
    print("[SEARCH] No object → turning 180° right")
    motors.turn_left(90)
    time.sleep(0.5)


# ---------------- SCAN + TURN ----------------
def scan_turn_move(step_name):
    print(f"\n[{step_name}] SCANNING...")

    result = scanner.find_object(threshold=20)

    if result is None:
        print("[FAIL] Scanner returned None")
        return None, None

    distance, angle = result

    if distance is None or angle is None:
        print("[FAIL] Lost object")
        return None, None

    print(f"[{step_name}] distance={distance:.1f}, angle={angle}")

    # ---------------- TURN ----------------
    turn_angle = ((90 + CENTER_OFFSET) - angle) * TURN_GAIN
    print(f"[{step_name}] TURN = {turn_angle:.1f}")

    if abs(turn_angle) < DEAD_ZONE:
        print(f"[{step_name}] Small angle → no turn")
    else:
        if turn_angle > 0:
            motors.turn_right(turn_angle)
        else:
            motors.turn_left(abs(turn_angle))

    time.sleep(0.5)

    return distance, angle


# ---------------- MAIN LOOP ----------------
def main():
    print("[START LOOP MODE]")

    while True:   # LOOP FOREVER
        motors.stop()

        # ---------------- OPEN CLAWS ----------------
        print("\n[ACTION] Open claws")
        claws.open_claws()
        time.sleep(1)

        # ---------------- CAMERA PHASE ----------------
        cam_distance = camera_scan_3x()

        if cam_distance is not None:
            move_dist = cam_distance / 4
            print(f"[CAMERA MOVE] Moving {move_dist:.1f} cm")
            motors.drive_cm(move_dist)
            time.sleep(0.5)
        else:
            turn_left_90()
            print("[CAMERA] Turning 90")

        # ---------------- SERVO SCAN LOOP ----------------
        distance = None
        angle = None

        for i in range(2):
            distance, angle = scan_turn_move(f"SCAN {i+1}")

            if distance is None:
                turn_left_90()
                continue

        if distance is None:
            print(f"[STEP] distance=None, angle={angle}")
        else:
            print(f"[STEP] distance={distance:.1f}, angle={angle}")
        # ---------------- FINAL APPROACH ----------------
        #if distance is None:
            #print("[RESET] No object found → restarting loop")
            #continue   # restart loop

        print(f"\n[FINAL DRIVE] {distance:.1f} cm")
        motors.drive_cm(distance)

        # ---------------- CLOSE CLAWS ----------------
        print("[ACTION] Close claws")
        claws.close_claws()
        time.sleep(1)

        # ---------------- COLOR DETECTION ----------------
        color = get_color()
        print(f"[RESULT] Ball color = {color}")

        # ---------------- MOVE INTO POSITION ----------------
        print("[ACTION] Moving forward 5 cm before release")
        motors.drive_cm(5)
        time.sleep(1)

        # ---------------- OPEN CLAWS ----------------
        print("[ACTION] Open claws")
        claws.open_claws()
        time.sleep(0.5)

        # ---------------- FIRE SOLENOID ----------------
        print("[ACTION] Firing solenoid")
        fire_solenoid()
        time.sleep(1)

        print("[CYCLE COMPLETE] Restarting...\n")
        time.sleep(1)


# ---------------- SAFE RUN ----------------
try:
    main()

except Exception as e:
    print("[ERROR]", e)

finally:
    print("[SAFE STOP]")
    motors.stop()
